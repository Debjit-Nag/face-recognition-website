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

When `FACE_STORAGE_BACKEND` is unset or set to `local`, registered names and face templates are saved in `guests.json`; cropped face images are saved in `faces/`. These files contain biometric data and are excluded from Git by `.gitignore`.

## Deploy online with Render

This is a Flask app, so GitHub Pages cannot run it. The `render.yaml` and `Dockerfile` files configure it as a Render web service.

1. Push the project changes to the `main` branch on GitHub.
2. Sign in to [Render](https://render.com/), choose **New** → **Blueprint**, and connect `Debjit-Nag/face-recognition-website`.
3. Select the repository's `render.yaml` and apply the Blueprint.
4. When the deploy finishes, open the `onrender.com` link shown in Render. Use that HTTPS link for the QR code.

The free Render service can sleep after 15 minutes without visitors, and its local files are erased when it restarts or sleeps. The first visit after sleep may take about a minute. Use the Google Drive setup below to retain registrations across restarts.

## Keep registrations in a dedicated Google Drive

The deployed app can store each cropped face photo and its recognition template in a private `Face Recognition Records` folder in the Drive account used for authorization. The template is required for recognition later. Live camera frames are sent to the server for matching but are not saved. Get each person's permission before registering them.

Use a dedicated project account, not a personal account. The app uses Google's narrow `drive.file` permission to create and manage the files it owns.

1. Sign in to Google Cloud Console with the dedicated project account. Create a Cloud project and enable the Google Drive API.
2. Configure the OAuth consent screen and include the `drive.file` scope. Set the app publishing status to **In production** before authorizing it. Refresh tokens issued while the app is in Testing expire after seven days. Google may also expire a refresh token after six months without use. If Drive access expires, the project owner must reconnect it. See [Google's OAuth token guidance](https://developers.google.com/identity/protocols/oauth2) and [Drive scope guidance](https://developers.google.com/workspace/drive/api/guides/api-specific-auth).
3. Create an OAuth client with type **Desktop app**, download its JSON file, and save it in the project as `google_oauth_client.json`.
4. In PowerShell, from the project folder, run:

   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe scripts\connect_google_drive.py .\google_oauth_client.json --expected-email your-project@gmail.com
   ```

   A browser opens. Sign in as the dedicated project account and approve Drive access. The script creates `.drive-credentials.env`; keep it private and never commit or send it in chat.
5. In the Render service, open **Environment → Secret Files → Add file**. Upload `.drive-credentials.env` and name it `drive-credentials.env`. Keep it private. `render.yaml` selects `google_drive` storage, and the app reads this file from Render's private secret-file directory.
6. Save the secret file and let Render redeploy. After verifying the deployment, the first registration creates the Drive folder and registry. Delete `.drive-credentials.env` from your PC after Render has saved it.

Google Drive retains the data across Render restarts as long as the project account remains available, has storage space, and its authorization remains valid. This is durable storage, not a lifetime guarantee. Anyone who can open the public app can attempt to register, so keep the Drive folder private and use registration only with permission.
