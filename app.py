from flask import Flask, render_template, request, jsonify
import face_recognition
import numpy as np
import cv2
import json
import base64
import os
import re
from PIL import Image
from io import BytesIO

app = Flask(__name__)

GUESTS_FILE = "guests.json"
FACES_FOLDER = "faces"

os.makedirs(FACES_FOLDER, exist_ok=True)


# ==========================================
# LOAD REGISTERED PEOPLE
# ==========================================

def load_guests():
    if not os.path.exists(GUESTS_FILE):
        return {}

    with open(GUESTS_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


# ==========================================
# SAVE REGISTERED PEOPLE
# ==========================================

def save_guests(guests):
    with open(GUESTS_FILE, "w", encoding="utf-8") as file:
        json.dump(guests, file, indent=4)


# ==========================================
# CONVERT BROWSER IMAGE
# ==========================================

def decode_browser_image(image_data):
    if not image_data:
        raise ValueError("No image received")

    if "," in image_data:
        image_data = image_data.split(",", 1)[1]

    image_bytes = base64.b64decode(image_data)

    pil_image = Image.open(
        BytesIO(image_bytes)
    ).convert("RGB")

    rgb_frame = np.asarray(
        pil_image,
        dtype=np.uint8
    )

    rgb_frame = np.ascontiguousarray(
        rgb_frame,
        dtype=np.uint8
    )

    bgr_frame = cv2.cvtColor(
        rgb_frame,
        cv2.COLOR_RGB2BGR
    )

    return rgb_frame, bgr_frame


# ==========================================
# HOME PAGE
# ==========================================

@app.route("/")
def home():
    return render_template("index.html")


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


# ==========================================
# FACE RECOGNITION API
# MULTIPLE FACE SUPPORT
# ==========================================

@app.route("/api/recognize", methods=["POST"])
def recognize():

    try:
        data = request.get_json()

        if not data or "image" not in data:
            return jsonify({
                "success": False,
                "faces": [],
                "message": "No image received"
            }), 400

        rgb_frame, _ = decode_browser_image(data["image"])

        print(
            "Recognition image:",
            rgb_frame.shape,
            rgb_frame.dtype,
            rgb_frame.flags["C_CONTIGUOUS"]
        )

        # Detect ALL faces in the image
        face_locations = face_recognition.face_locations(
            rgb_frame
        )

        if len(face_locations) == 0:
            return jsonify({
                "success": False,
                "faces": [],
                "message": "No face detected"
            })

        # Create an encoding for EVERY detected face
        face_encodings = face_recognition.face_encodings(
            rgb_frame,
            face_locations
        )

        guests = load_guests()

        known_names = []
        known_encodings = []

        for name, guest in guests.items():

            if "encoding" not in guest:
                continue

            encoding = np.asarray(
                guest["encoding"],
                dtype=np.float64
            )

            if encoding.shape == (128,):
                known_names.append(name)
                known_encodings.append(encoding)

        results = []

        # Recognize EACH detected face separately
        for index, unknown_encoding in enumerate(face_encodings):

            result = {
                "face_index": index,
                "recognized": False,
                "name": "Unknown",
                "confidence": 0.0,
                "distance": None,
                "box": {
                    "top": face_locations[index][0],
                    "right": face_locations[index][1],
                    "bottom": face_locations[index][2],
                    "left": face_locations[index][3]
                }
            }

            if known_encodings:

                distances = face_recognition.face_distance(
                    known_encodings,
                    unknown_encoding
                )

                best_index = int(
                    np.argmin(distances)
                )

                best_distance = float(
                    distances[best_index]
                )

                threshold = 0.45

                confidence = max(
                    0.0,
                    min(
                        1.0,
                        1.0 - best_distance
                    )
                )

                result["distance"] = best_distance
                result["confidence"] = confidence

                if best_distance < threshold:
                    result["recognized"] = True
                    result["name"] = known_names[best_index]

            results.append(result)

        return jsonify({
            "success": True,
            "faces": results,
            "face_count": len(results)
        })

    except Exception as e:

        print(
            "Recognition error:",
            repr(e)
        )

        return jsonify({
            "success": False,
            "faces": [],
            "message": str(e)
        }), 500


# ==========================================
# REGISTER FACE API
#
# If multiple faces are visible:
# - first request returns multiple_faces
# - second request can send face_index
# - each selected face gets its own name
# ==========================================

@app.route("/api/register", methods=["POST"])
def register():

    try:

        data = request.get_json()

        if not data:
            return jsonify({
                "success": False,
                "message": "No data received"
            }), 400

        name = data.get(
            "name",
            ""
        ).strip()

        image_data = data.get(
            "image",
            ""
        )

        # face_index is optional.
        # It is required only when there are multiple faces.
        face_index_raw = data.get(
            "face_index",
            None
        )

        if not name:
            return jsonify({
                "success": False,
                "message": "Please enter a name"
            }), 400

        if not image_data:
            return jsonify({
                "success": False,
                "message": "No image received"
            }), 400

        if len(name) > 100:
            return jsonify({
                "success": False,
                "message": "Name is too long"
            }), 400

        # Convert browser image
        rgb_frame, bgr_frame = decode_browser_image(
            image_data
        )

        print(
            "Registration image:",
            rgb_frame.shape,
            rgb_frame.dtype,
            rgb_frame.flags["C_CONTIGUOUS"]
        )

        # Detect ALL faces
        face_locations = face_recognition.face_locations(
            rgb_frame
        )

        face_count = len(face_locations)

        if face_count == 0:
            return jsonify({
                "success": False,
                "multiple_faces": False,
                "message": (
                    "No face detected. "
                    "Please face the camera."
                )
            }), 400

        # If multiple faces are detected and no face_index
        # was supplied, tell the frontend to ask for
        # a separate name for each face.
        if face_count > 1 and face_index_raw is None:

            return jsonify({
                "success": False,
                "multiple_faces": True,
                "face_count": face_count,
                "faces": [
                    {
                        "face_index": i,
                        "label": f"Face {i + 1}"
                    }
                    for i in range(face_count)
                ],
                "message": (
                    f"{face_count} faces detected. "
                    "Enter a name for each face."
                )
            })

        # Determine which face to register
        if face_index_raw is None:
            face_index = 0
        else:
            try:
                face_index = int(face_index_raw)
            except (TypeError, ValueError):
                return jsonify({
                    "success": False,
                    "message": "Invalid face index"
                }), 400

        if face_index < 0 or face_index >= face_count:
            return jsonify({
                "success": False,
                "message": "Selected face does not exist"
            }), 400

        selected_location = face_locations[face_index]

        # Encode ONLY the selected face
        selected_encoding_list = face_recognition.face_encodings(
            rgb_frame,
            [selected_location]
        )

        if not selected_encoding_list:
            return jsonify({
                "success": False,
                "message": (
                    f"Could not create encoding for "
                    f"Face {face_index + 1}"
                )
            }), 400

        encoding = selected_encoding_list[0]

        # Load existing database
        guests = load_guests()

        if name in guests:
            return jsonify({
                "success": False,
                "message": f"{name} is already registered."
            }), 409

        # Create safe filename
        safe_name = re.sub(
            r"[^A-Za-z0-9_-]+",
            "_",
            name
        ).strip("_")

        if not safe_name:
            safe_name = "person"

        filename = safe_name + ".jpg"
        counter = 1

        while os.path.exists(
            os.path.join(
                FACES_FOLDER,
                filename
            )
        ):
            filename = (
                f"{safe_name}_{counter}.jpg"
            )
            counter += 1

        # Save a crop of the SELECTED face.
        # This prevents another person's face in the same
        # camera frame from being stored with this person.
        top, right, bottom, left = selected_location

        margin = 30

        top = max(0, top - margin)
        right = min(bgr_frame.shape[1], right + margin)
        bottom = min(bgr_frame.shape[0], bottom + margin)
        left = max(0, left - margin)

        face_crop = bgr_frame[
            top:bottom,
            left:right
        ]

        if face_crop.size == 0:
            return jsonify({
                "success": False,
                "message": "Could not crop selected face"
            }), 400

        image_path = os.path.join(
            FACES_FOLDER,
            filename
        )

        cv2.imwrite(
            image_path,
            face_crop
        )

        # Add person to database
        guests[name] = {
            "encoding": encoding.tolist(),
            "image": f"faces/{filename}"
        }

        save_guests(guests)

        print(
            f"Registered successfully: {name} "
            f"(Face {face_index + 1} of {face_count})"
        )

        return jsonify({
            "success": True,
            "message": (
                f"{name} registered successfully "
                f"from Face {face_index + 1}!"
            ),
            "name": name,
            "face_index": face_index,
            "face_count": face_count,
            "image": f"faces/{filename}"
        })

    except Exception as e:

        print(
            "Registration error:",
            repr(e)
        )

        return jsonify({
            "success": False,
            "message": str(e)
        }), 500


# ==========================================
# START SERVER
# ==========================================

if __name__ == "__main__":

    print("===================================")
    print(" Face Recognition Website")
    print(" Multiple Face Recognition Enabled")
    print("===================================")
    print("Website: http://127.0.0.1:5000")
    print("===================================")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
