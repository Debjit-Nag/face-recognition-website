# Face Recognition Website

A Flask web app for registering people and recognizing one or more faces from a webcam.

## Run locally (PowerShell)

Requires Python 3.14. Open PowerShell in the cloned project folder, then run:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your browser. Camera access works on localhost.

## Local recognition data

Registered names and face encodings are saved in `guests.json`; cropped face images are saved in `faces/`. These files contain personal biometric data and are excluded from Git by `.gitignore`. A fresh checkout starts with no registered people.
