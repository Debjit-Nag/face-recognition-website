"""Private Google Drive storage for registered face records."""

import json
import os
import threading
import time
import uuid
from pathlib import Path

import requests


class DriveStorageError(RuntimeError):
    """Raised when persistent Drive storage is unavailable."""


class GoogleDriveStorage:
    API_ROOT = "https://www.googleapis.com/drive/v3"
    UPLOAD_ROOT = "https://www.googleapis.com/upload/drive/v3"
    TOKEN_URL = "https://oauth2.googleapis.com/token"
    SCOPE = "https://www.googleapis.com/auth/drive.file"
    FOLDER_NAME = "Face Recognition Records"
    REGISTRY_NAME = "face_registry.json"

    def __init__(self):
        self._load_render_secret_file()
        self.client_id = os.getenv("GOOGLE_DRIVE_CLIENT_ID", "").strip()
        self.client_secret = os.getenv("GOOGLE_DRIVE_CLIENT_SECRET", "").strip()
        self.refresh_token = os.getenv("GOOGLE_DRIVE_REFRESH_TOKEN", "").strip()

        self._access_token = None
        self._token_expires_at = 0
        self._auth_lock = threading.RLock()
        self._folder_id = None
        self._folder_lock = threading.RLock()

    @staticmethod
    def _load_render_secret_file():
        secret_file = Path(
            os.getenv(
                "GOOGLE_DRIVE_CREDENTIALS_FILE",
                "/etc/secrets/drive-credentials.env",
            )
        )
        try:
            contents = secret_file.read_text(encoding="utf-8")
        except FileNotFoundError:
            return
        except OSError as error:
            raise DriveStorageError(
                "Could not read the private Google Drive credentials file."
            ) from error

        for line in contents.splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            if key.startswith("GOOGLE_DRIVE_"):
                os.environ.setdefault(key, value.strip())

    @property
    def is_configured(self):
        return bool(self.client_id and self.client_secret and self.refresh_token)

    def _get_access_token(self, force_refresh=False):
        if not self.is_configured:
            raise DriveStorageError(
                "Google Drive storage is not connected yet. Ask the project owner to finish setup."
            )

        with self._auth_lock:
            if (
                not force_refresh
                and self._access_token
                and time.monotonic() < self._token_expires_at - 60
            ):
                return self._access_token

            try:
                response = requests.post(
                    self.TOKEN_URL,
                    data={
                        "client_id": self.client_id,
                        "client_secret": self.client_secret,
                        "refresh_token": self.refresh_token,
                        "grant_type": "refresh_token",
                        "scope": self.SCOPE,
                    },
                    timeout=20,
                )
            except requests.RequestException as error:
                raise DriveStorageError(
                    "Could not contact Google to refresh Drive access. Try again later."
                ) from error

            try:
                token_data = response.json()
            except ValueError as error:
                raise DriveStorageError(
                    "Google returned an unreadable authorization response."
                ) from error

            if not response.ok or "access_token" not in token_data:
                if token_data.get("error") == "invalid_grant":
                    raise DriveStorageError(
                        "Google Drive access expired or was revoked. The project owner must reconnect the account."
                    )
                raise DriveStorageError(
                    "Google Drive authorization failed. Check the project account settings."
                )

            self._access_token = token_data["access_token"]
            self._token_expires_at = time.monotonic() + int(
                token_data.get("expires_in", 3600)
            )
            return self._access_token

    @staticmethod
    def _error_message(response):
        try:
            payload = response.json()
            error = payload.get("error", {})
            message = error.get("message", "") if isinstance(error, dict) else ""
        except ValueError:
            message = ""

        if message:
            return f"Google Drive request failed (HTTP {response.status_code}): {message[:180]}"
        return f"Google Drive request failed (HTTP {response.status_code})."

    def _request(self, method, url, **kwargs):
        headers = dict(kwargs.pop("headers", {}))
        timeout = kwargs.pop("timeout", 30)

        for attempt in range(2):
            headers["Authorization"] = f"Bearer {self._get_access_token(force_refresh=attempt > 0)}"

            try:
                response = requests.request(
                    method,
                    url,
                    headers=headers,
                    timeout=timeout,
                    **kwargs,
                )
            except requests.RequestException as error:
                raise DriveStorageError(
                    "Could not reach Google Drive. Check the server connection and try again."
                ) from error

            if response.status_code == 401 and attempt == 0:
                continue
            if not response.ok:
                raise DriveStorageError(self._error_message(response))
            return response

        raise DriveStorageError("Google Drive authorization was rejected.")

    def _ensure_folder(self):
        with self._folder_lock:
            if self._folder_id:
                return self._folder_id

            query = (
                f"name = '{self.FOLDER_NAME}' and "
                "mimeType = 'application/vnd.google-apps.folder' and trashed = false"
            )
            response = self._request(
                "GET",
                f"{self.API_ROOT}/files",
                params={"q": query, "pageSize": 10, "fields": "files(id,name)"},
            )
            folders = response.json().get("files", [])

            if folders:
                self._folder_id = folders[0]["id"]
                return self._folder_id

            response = self._request(
                "POST",
                f"{self.API_ROOT}/files",
                json={
                    "name": self.FOLDER_NAME,
                    "mimeType": "application/vnd.google-apps.folder",
                },
                params={"fields": "id"},
            )
            self._folder_id = response.json()["id"]
            return self._folder_id

    def _find_file(self, name):
        folder_id = self._ensure_folder()
        query = f"'{folder_id}' in parents and name = '{name}' and trashed = false"
        response = self._request(
            "GET",
            f"{self.API_ROOT}/files",
            params={"q": query, "pageSize": 10, "fields": "files(id,name)"},
        )
        files = response.json().get("files", [])
        return files[0]["id"] if files else None

    @staticmethod
    def _multipart_body(metadata, content, mime_type):
        boundary = f"drive-boundary-{uuid.uuid4().hex}"
        metadata_bytes = json.dumps(metadata, ensure_ascii=False).encode("utf-8")
        body = (
            f"--{boundary}\r\n".encode("ascii")
            + b"Content-Type: application/json; charset=UTF-8\r\n\r\n"
            + metadata_bytes
            + f"\r\n--{boundary}\r\n".encode("ascii")
            + f"Content-Type: {mime_type}\r\n\r\n".encode("ascii")
            + content
            + f"\r\n--{boundary}--\r\n".encode("ascii")
        )
        return body, f"multipart/related; boundary={boundary}"

    def _create_file(self, name, content, mime_type):
        metadata = {
            "name": name,
            "mimeType": mime_type,
            "parents": [self._ensure_folder()],
        }
        body, content_type = self._multipart_body(metadata, content, mime_type)
        response = self._request(
            "POST",
            f"{self.UPLOAD_ROOT}/files",
            params={"uploadType": "multipart", "fields": "id"},
            headers={"Content-Type": content_type},
            data=body,
        )
        return response.json()["id"]

    def upload_face_image(self, filename, image_bytes):
        return self._create_file(filename, image_bytes, "image/jpeg")

    def delete_file(self, file_id):
        if not file_id:
            return
        try:
            self._request("DELETE", f"{self.API_ROOT}/files/{file_id}")
        except DriveStorageError as error:
            if "HTTP 404" not in str(error):
                raise

    def load_registry(self):
        file_id = self._find_file(self.REGISTRY_NAME)
        if not file_id:
            return {}

        response = self._request(
            "GET",
            f"{self.API_ROOT}/files/{file_id}",
            params={"alt": "media"},
        )
        try:
            registry = response.json()
        except ValueError as error:
            raise DriveStorageError(
                "The saved Drive face registry is not valid JSON."
            ) from error

        if not isinstance(registry, dict):
            raise DriveStorageError(
                "The saved Drive face registry has an invalid format."
            )
        return registry

    def save_registry(self, registry):
        content = json.dumps(registry, indent=2, ensure_ascii=False).encode("utf-8")
        file_id = self._find_file(self.REGISTRY_NAME)

        if not file_id:
            self._create_file(self.REGISTRY_NAME, content, "application/json")
            return

        self._request(
            "PATCH",
            f"{self.UPLOAD_ROOT}/files/{file_id}",
            params={"uploadType": "media"},
            headers={"Content-Type": "application/json; charset=UTF-8"},
            data=content,
        )
