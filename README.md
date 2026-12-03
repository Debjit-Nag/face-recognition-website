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

## Deploy online with Render

This is a Flask app, so GitHub Pages cannot run it. The `render.yaml` and `Dockerfile` files configure it as a Render web service.

1. Push the project changes to the `main` branch on GitHub.
2. Sign in to [Render](https://render.com/), choose **New** → **Blueprint**, and connect `Debjit-Nag/face-recognition-website`.
3. Select the repository's `render.yaml` and apply the Blueprint.
4. When the deploy finishes, open the `onrender.com` link shown in Render. Use that HTTPS link for the QR code.

The free Render service is for demos: it can sleep after 15 minutes without visitors, and its saved files are erased when it restarts or sleeps. The first visit after sleep may take about a minute. Registered face encodings and face crops are saved on the server while it is running, so use only consenting volunteers and don't enter real student data.

Anyone who can open the public app can use its registration feature. Add access protection before using real personal data.
