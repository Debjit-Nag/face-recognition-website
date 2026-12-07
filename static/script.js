// =========================================================
// FACE RECOGNITION WEBSITE
// ONE-PERSON REGISTRATION / MULTI-FACE RECOGNITION
// =========================================================
// Features:
// 1. Live camera
// 2. Multiple face recognition
// 3. Register one person at a time
// 4. Online / Offline server status
// 5. Dynamic time-based greeting
// 6. Capture preview
// 7. Confidence display
// =========================================================


// =========================================================
// API
// =========================================================

const API = {
    register: "/api/register",
    recognize: "/api/recognize"
};


async function readApiJson(response, action) {

    let data;

    try {

        data = await response.json();

    } catch (error) {

        throw new Error(
            `${action} could not finish: the server returned an empty or invalid response (HTTP ${response.status}). Please wait a few seconds and try again.`
        );
    }


    if (!response.ok) {

        throw new Error(
            data.message || `${action} failed (HTTP ${response.status}).`
        );
    }


    return data;
}


// =========================================================
// GET ELEMENTS
// =========================================================

const video =
    document.getElementById("video");

const cameraFrame =
    document.querySelector(".camera-frame");

const canvas =
    document.getElementById("canvas");

const cameraPlaceholder =
    document.getElementById("cameraPlaceholder");

const faceHint =
    document.getElementById("faceHint");

const startBtn =
    document.getElementById("startBtn");

const captureBtn =
    document.getElementById("captureBtn");

const stopBtn =
    document.getElementById("stopBtn");

const switchCameraBtn =
    document.getElementById("switchCameraBtn");

const mirrorCameraBtn =
    document.getElementById("mirrorCameraBtn");

const resultBox =
    document.getElementById("resultBox");

const resultIcon =
    document.getElementById("resultIcon");

const resultName =
    document.getElementById("resultName");

const resultMessage =
    document.getElementById("resultMessage");

const preview =
    document.getElementById("preview");

const previewEmpty =
    document.getElementById("previewEmpty");

const nameInput =
    document.getElementById("nameInput");

const registerBtn =
    document.getElementById("registerBtn");

const registerMessage =
    document.getElementById("registerMessage");

const faceConsent =
    document.getElementById("faceConsent");


// =========================================================
// VARIABLES
// =========================================================

let stream = null;

let cameraFacingMode = "user";

let mirrorPreviewEnabled = false;

let recognitionTimer = null;

let recognizing = false;

let recognitionInFlight = false;

let serverOnline = false;


// =========================================================
// TIME-BASED GREETING
// =========================================================

function updateGreeting() {

    const greeting =
        document.querySelector(".greeting");

    if (!greeting) {
        return;
    }

    const hour =
        new Date().getHours();

    let message = "";

    if (hour >= 5 && hour < 12) {

        message = "Good morning 👋";

    } else if (hour >= 12 && hour < 17) {

        message = "Good afternoon 👋";

    } else if (hour >= 17 && hour < 21) {

        message = "Good evening 👋";

    } else {

        message = "Good night 👋";
    }

    greeting.textContent =
        message;
}


// =========================================================
// SERVER STATUS
// =========================================================

function setServerStatus(online) {

    serverOnline = online;

    /*
     * Your current design uses .mini-status
     * for the Live Recognition status.
     *
     * .status-pill is also included in case
     * your header contains that element.
     */

    const statusElements =
        document.querySelectorAll(
            ".mini-status, .status-pill"
        );

    if (!statusElements.length) {

        console.warn(
            "Status element not found"
        );

        return;
    }


    statusElements.forEach(
        statusElement => {

            if (online) {

                statusElement.innerHTML =
                    `
                    <span
                        class="status-dot"
                        style="
                            background:#56c271;
                            box-shadow:0 0 9px rgba(86,194,113,.65);
                        "
                    ></span>
                    ONLINE
                    `;

                statusElement.style.color =
                    "#8ee6a0";

                statusElement.style.borderColor =
                    "rgba(86,194,113,.35)";

                statusElement.style.background =
                    "rgba(86,194,113,.08)";

                statusElement.classList.add(
                    "live"
                );

            } else {

                statusElement.innerHTML =
                    `
                    <span
                        class="status-dot"
                        style="
                            background:#ff4d5f;
                            box-shadow:0 0 9px rgba(255,77,95,.65);
                        "
                    ></span>
                    OFFLINE
                    `;

                statusElement.style.color =
                    "#ff9aa5";

                statusElement.style.borderColor =
                    "rgba(255,77,95,.35)";

                statusElement.style.background =
                    "rgba(255,77,95,.08)";

                statusElement.classList.remove(
                    "live"
                );
            }
        }
    );
}


// =========================================================
// CHECK FLASK SERVER
// =========================================================

async function checkServerStatus() {

    try {

        const response =
            await fetch(
                "/health",
                {
                    method: "GET",
                    cache: "no-store"
                }
            );

        if (response.ok) {

            console.log(
                "Flask server: ONLINE"
            );

            setServerStatus(true);

        } else {

            console.log(
                "Flask server: OFFLINE",
                response.status
            );

            setServerStatus(false);
        }

    } catch (error) {

        console.error(
            "Flask server check failed:",
            error
        );

        setServerStatus(false);
    }
}


// =========================================================
// INITIAL PAGE STATUS
// =========================================================

updateGreeting();

checkServerStatus();


// Update greeting every minute

setInterval(
    updateGreeting,
    60000
);


// Check Flask every 10 seconds

setInterval(
    checkServerStatus,
    10000
);


// =========================================================
// START CAMERA
// =========================================================

async function startCamera() {

    try {

        if (stream) {

            stopCamera();
        }


        stream =
            await navigator.mediaDevices.getUserMedia({

                video: {

                    width: {
                        ideal: 1280
                    },

                    height: {
                        ideal: 720
                    },

                    facingMode: {
                        ideal: cameraFacingMode
                    }
                },

                audio: false
            });

        const actualFacingMode = stream.getVideoTracks()[0]
            ?.getSettings()
            ?.facingMode;
        if (actualFacingMode === "user" || actualFacingMode === "environment") {
            cameraFacingMode = actualFacingMode;
        }

        video.srcObject =
            stream;


        video.style.display =
            "block";

        video.style.visibility =
            "visible";

        video.style.opacity =
            "1";


        // Keep normal camera orientation

        video.style.transform =
            "none";

        video.style.webkitTransform =
            "none";


        await video.play();


        if (cameraPlaceholder) {

            cameraPlaceholder.style.display =
                "none";
        }


        console.log(
            "Camera:",
            video.videoWidth,
            "x",
            video.videoHeight
        );


        if (startBtn) {

            startBtn.disabled =
                true;
        }


        if (stopBtn) {

            stopBtn.disabled =
                false;
        }


        if (captureBtn) {

            captureBtn.disabled =
                false;
        }

        if (switchCameraBtn) {
            switchCameraBtn.disabled = false;
            switchCameraBtn.textContent = cameraFacingMode === "environment"
                ? "🔄 Switch to Front Camera"
                : "🔄 Switch to Rear Camera";
        }

        if (mirrorCameraBtn) {
            mirrorCameraBtn.disabled = false;
            mirrorCameraBtn.textContent = mirrorPreviewEnabled
                ? "🪞 Mirror Preview: On"
                : "🪞 Mirror Preview: Off";
        }


        if (faceHint) {

            const cameraLabel = cameraFacingMode === "environment"
                ? "Rear camera"
                : "Front camera";
            faceHint.textContent = `${cameraLabel} • Detects and identifies multiple faces`;
        }


        setServerStatus(true);


        startRecognition();

    } catch (error) {

        console.error(
            "Camera error:",
            error
        );

        setRecognitionStatus(
            "unknown",
            "!",
            "Camera unavailable"
        );


        if (resultName) {

            resultName.textContent =
                "Camera Error";
        }


        if (resultMessage) {

            resultMessage.textContent =
                error.message ||
                "Could not access the camera.";
        }
    }
}


async function switchCamera() {
    if (!stream) {
        return;
    }

    const currentMode = stream.getVideoTracks()[0]
        ?.getSettings()
        ?.facingMode || cameraFacingMode;
    const requestedMode = currentMode === "user" ? "environment" : "user";

    stopCamera();
    cameraFacingMode = requestedMode;
    await startCamera();

    if (!stream) {
        cameraFacingMode = currentMode;
        await startCamera();
        if (faceHint) {
            faceHint.textContent = "Could not switch cameras; keeping the previous camera.";
        }
        return;
    }

    const activeMode = stream.getVideoTracks()[0]
        ?.getSettings()
        ?.facingMode;
    if (activeMode && activeMode === currentMode && faceHint) {
        faceHint.textContent = "This device may only provide one camera.";
    }
}


function toggleMirrorPreview() {
    mirrorPreviewEnabled = !mirrorPreviewEnabled;
    cameraFrame?.classList.toggle("camera-frame-mirrored", mirrorPreviewEnabled);

    if (mirrorCameraBtn) {
        mirrorCameraBtn.textContent = mirrorPreviewEnabled
            ? "🪞 Mirror Preview: On"
            : "🪞 Mirror Preview: Off";
    }
}


// =========================================================
// STOP CAMERA
// =========================================================

function stopCamera() {

    stopRecognition();


    if (stream) {

        stream
            .getTracks()
            .forEach(
                track => {
                    track.stop();
                }
            );

        stream = null;
    }


    if (video) {

        video.srcObject =
            null;

        video.style.display =
            "none";
    }


    if (cameraPlaceholder) {

        cameraPlaceholder.style.display =
            "flex";
    }


    if (startBtn) {

        startBtn.disabled =
            false;
    }


    if (stopBtn) {

        stopBtn.disabled =
            true;
    }


    if (captureBtn) {

        captureBtn.disabled =
            true;
    }

    if (switchCameraBtn) {
        switchCameraBtn.disabled = true;
    }

    if (mirrorCameraBtn) {
        mirrorCameraBtn.disabled = true;
    }
}


// =========================================================
// CAPTURE CURRENT CAMERA FRAME
// =========================================================

function captureFrame(maxDimension = 0) {

    if (
        !video ||
        !canvas ||
        !video.videoWidth ||
        !video.videoHeight
    ) {

        return null;
    }


    const scale = maxDimension > 0
        ? Math.min(1, maxDimension / Math.max(video.videoWidth, video.videoHeight))
        : 1;

    canvas.width =
        Math.round(video.videoWidth * scale);

    canvas.height =
        Math.round(video.videoHeight * scale);


    const ctx =
        canvas.getContext("2d");


    if (!ctx) {

        return null;
    }


    ctx.clearRect(
        0,
        0,
        canvas.width,
        canvas.height
    );


    ctx.drawImage(
        video,
        0,
        0,
        canvas.width,
        canvas.height
    );


    return canvas.toDataURL(
        "image/jpeg",
        0.85
    );
}


// =========================================================
// START RECOGNITION
// =========================================================

function startRecognition() {

    if (recognizing) {

        return;
    }


    recognizing =
        true;


    recognizeFace();


    recognitionTimer =
        setInterval(
            recognizeFace,
            4000
        );
}


// =========================================================
// STOP RECOGNITION
// =========================================================

function stopRecognition() {

    recognizing =
        false;


    if (recognitionTimer) {

        clearInterval(
            recognitionTimer
        );

        recognitionTimer =
            null;
    }
}


// =========================================================
// SEND FRAME TO FLASK
// =========================================================

async function recognizeFace() {

    if (
        !stream ||
        !recognizing
    ) {

        return;
    }


    if (recognitionInFlight) {

        return;
    }


    recognitionInFlight = true;


    try {

        const image =
            captureFrame(800);


        if (!image) {

            return;
        }

        const response =
            await fetch(
                API.recognize,
                {

                    method: "POST",

                    headers: {
                        "Content-Type":
                            "application/json"
                    },

                    body:
                        JSON.stringify({
                            image: image
                        })
                }
            );


        const data =
            await readApiJson(response, "Face recognition");


        console.log(
            "Recognition:",
            data
        );


        setServerStatus(true);


        displayRecognitionResults(
            data
        );

    } catch (error) {

        console.error(
            "Recognition error:",
            error
        );


        setServerStatus(false);

    } finally {

        recognitionInFlight = false;
    }
}


// =========================================================
// DISPLAY MULTIPLE FACE RESULTS
// WITH CONFIDENCE ONLY
// =========================================================

function setRecognitionStatus(status, icon, label) {

    if (!resultBox || !resultIcon) {
        return;
    }

    resultBox.classList.remove(
        "neutral",
        "recognized",
        "unknown",
        "mixed"
    );

    resultBox.classList.add(status);
    resultIcon.textContent = icon;
    resultIcon.setAttribute("aria-label", label);
    resultIcon.title = label;
}


function displayRecognitionResults(data) {

    if (!resultBox) {

        return;
    }


    // -----------------------------------------------------
    // No faces
    // -----------------------------------------------------

    if (
        !data ||
        !data.faces ||
        data.faces.length === 0
    ) {

        setRecognitionStatus(
            "unknown",
            "!",
            "No face detected"
        );

        resultName.textContent =
            "No Face Detected";

        resultMessage.textContent =
            "Please look at the camera.";

        return;
    }


    // -----------------------------------------------------
    // Number of faces
    // -----------------------------------------------------

    const faceCount =
        data.faces.length;

    const recognizedCount =
        data.faces.filter(face => face.recognized).length;

    if (recognizedCount === faceCount) {
        setRecognitionStatus(
            "recognized",
            "✓",
            "All detected faces recognized"
        );
    } else if (recognizedCount === 0) {
        setRecognitionStatus(
            "unknown",
            "?",
            "No registered person matched"
        );
    } else {
        setRecognitionStatus(
            "mixed",
            "!",
            "Some faces are unknown"
        );
    }


    let html =
        "";


    // -----------------------------------------------------
    // Process every face
    // -----------------------------------------------------

    data.faces.forEach(
        (face, index) => {

            const name =
                face.name ||
                "Unknown";


            // Backend sends confidence
            // between 0 and 1.
            //
            // Convert it to percentage.

            const confidence =
                typeof face.confidence === "number"
                    ? (face.confidence * 100).toFixed(1)
                    : "0.0";


            // -------------------------------------------------
            // Recognized
            // -------------------------------------------------

            if (face.recognized) {

                html +=
                    `
                    <div class="face-result recognized">

                        <strong>
                            Face ${index + 1}:
                        </strong>

                        ${escapeHTML(name)}

                        <br>

                        <small>
                            Confidence:
                            <strong>
                                ${confidence}%
                            </strong>
                        </small>

                    </div>
                    `;

            }


            // -------------------------------------------------
            // Unknown
            // -------------------------------------------------

            else {

                html +=
                    `
                    <div class="face-result unknown">

                        <strong>
                            Face ${index + 1}:
                        </strong>

                        Unknown

                        <br>

                        <small>
                            Confidence:
                            <strong>
                                ${confidence}%
                            </strong>
                        </small>

                    </div>
                    `;
            }
        }
    );


    // -----------------------------------------------------
    // Main heading
    // -----------------------------------------------------

    resultName.textContent =
        `${faceCount} Face${faceCount > 1 ? "s" : ""} Detected`;


    // -----------------------------------------------------
    // Show result
    // -----------------------------------------------------

    resultMessage.innerHTML =
        html;
}


// =========================================================
// ESCAPE HTML
// =========================================================

function escapeHTML(text) {

    const div =
        document.createElement("div");


    div.textContent =
        String(text);


    return div.innerHTML;
}


// =========================================================
// MAIN REGISTRATION BUTTON
// =========================================================

if (registerBtn) {

    registerBtn.addEventListener(
        "click",
        async function () {


            const name =
                nameInput ?
                nameInput.value.trim() :
                "";


            if (!name) {

                if (registerMessage) {

                    registerMessage.textContent =
                        "Please enter a name.";
                }

                return;
            }


            if (!faceConsent || !faceConsent.checked) {

                if (registerMessage) {

                    registerMessage.textContent =
                        "Please get permission and check the consent box first.";
                }

                return;
            }


            const image =
                captureFrame();


            if (!image) {

                if (registerMessage) {

                    registerMessage.textContent =
                        "Start the camera first.";
                }

                return;
            }


            registerBtn.disabled =
                true;


            if (registerMessage) {

                registerMessage.textContent =
                    "Checking faces...";
            }


            try {

                const response =
                    await fetch(
                        API.register,
                        {

                            method: "POST",

                            headers: {
                                "Content-Type":
                                    "application/json"
                            },

                            body:
                                JSON.stringify({

                                    name:
                                        name,

                                    image:
                                        image,

                                    consent:
                                        true
                                })
                        }
                    );


                const data =
                    await readApiJson(response, "Registration");


                console.log(
                    "Registration:",
                    data
                );


                // Flask responded

                setServerStatus(true);


                // -------------------------------------------------
                // Single face success
                // -------------------------------------------------

                if (data.success) {

                    if (faceConsent) {

                        faceConsent.checked = false;
                    }

                    if (registerMessage) {

                        registerMessage.textContent =
                            data.message ||
                            "Registration successful!";
                    }


                    if (nameInput) {

                        nameInput.value =
                            "";
                    }


                } else {

                    if (registerMessage) {

                        registerMessage.textContent =
                            data.message ||
                            "Registration failed.";
                    }
                }


            } catch (error) {

                console.error(
                    "Registration error:",
                    error
                );


                setServerStatus(
                    false
                );


                if (registerMessage) {

                    registerMessage.textContent =
                        error.message ||
                        "Server error during registration.";
                }


            } finally {

                registerBtn.disabled =
                    false;
            }
        }
    );
}


// =========================================================
// START BUTTON
// =========================================================

if (startBtn) {

    startBtn.addEventListener(
        "click",
        startCamera
    );
}


// =========================================================
// STOP BUTTON
// =========================================================

if (stopBtn) {

    stopBtn.addEventListener(
        "click",
        stopCamera
    );
}


if (switchCameraBtn) {
    switchCameraBtn.addEventListener("click", switchCamera);
}


if (mirrorCameraBtn) {
    mirrorCameraBtn.addEventListener("click", toggleMirrorPreview);
}


// =========================================================
// CAPTURE BUTTON
// =========================================================

if (captureBtn) {

    captureBtn.addEventListener(
        "click",
        function () {

            const image =
                captureFrame();


            if (!image) {

                return;
            }


            if (preview) {

                preview.src =
                    image;

                preview.style.display =
                    "block";
            }


            if (previewEmpty) {

                previewEmpty.style.display =
                    "none";
            }


            console.log(
                "Frame captured successfully"
            );
        }
    );
}


// =========================================================
// PAGE LOAD
// =========================================================

document.addEventListener(
    "DOMContentLoaded",
    function () {

        updateGreeting();

        checkServerStatus();
    }
);


// =========================================================
// CLEANUP
// =========================================================

window.addEventListener(
    "beforeunload",
    function () {

        stopRecognition();


        if (stream) {

            stream
                .getTracks()
                .forEach(
                    track => {
                        track.stop();
                    }
                );
        }
    }
);
