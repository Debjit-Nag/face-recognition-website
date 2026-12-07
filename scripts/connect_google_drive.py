"""Authorize this project to save face records in a private Google Drive."""

import argparse
import os
from pathlib import Path

# Google can grant only the scopes selected on its granular consent screen.
# Let oauthlib return that token so we can report the missing Drive scope clearly.
os.environ.setdefault("OAUTHLIB_RELAX_TOKEN_SCOPE", "1")

from google_auth_oauthlib.flow import InstalledAppFlow
import requests


DRIVE_FILE_SCOPE = "https://www.googleapis.com/auth/drive.file"
EMAIL_SCOPE = "https://www.googleapis.com/auth/userinfo.email"
USER_INFO_URL = "https://www.googleapis.com/oauth2/v2/userinfo"
REVOKE_URL = "https://oauth2.googleapis.com/revoke"


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Sign in to the dedicated project Google account and create a local "
            "environment file for Render."
        )
    )
    parser.add_argument(
        "client_secrets",
        help="Path to the Desktop OAuth client JSON downloaded from Google Cloud.",
    )
    parser.add_argument(
        "--expected-email",
        required=True,
        help="The dedicated project account that is allowed to own the Drive records.",
    )
    args = parser.parse_args()

    client_secrets = Path(args.client_secrets).expanduser().resolve()
    output_path = Path(".drive-credentials.env").resolve()

    if not client_secrets.is_file():
        raise SystemExit(f"OAuth client file was not found: {client_secrets}")
    if output_path.exists():
        raise SystemExit(
            f"{output_path.name} already exists. Move it safely before creating a new one."
        )

    flow = InstalledAppFlow.from_client_secrets_file(
        str(client_secrets),
        scopes=[DRIVE_FILE_SCOPE, "openid", EMAIL_SCOPE],
    )
    credentials = flow.run_local_server(
        host="localhost",
        port=0,
        access_type="offline",
        prompt="consent",
    )

    granted_scopes = set(credentials.granted_scopes or credentials.scopes or [])
    if DRIVE_FILE_SCOPE not in granted_scopes:
        raise SystemExit(
            "Google sign-in succeeded, but Drive file access was not approved. "
            "Run this again and make sure the Google consent screen includes "
            "the permission to create and manage files used by this app. "
            "No credentials file was written."
        )

    if not credentials.refresh_token:
        raise SystemExit(
            "Google did not return a refresh token. Re-run authorization and approve offline access."
        )

    try:
        identity_response = requests.get(
            USER_INFO_URL,
            headers={"Authorization": f"Bearer {credentials.token}"},
            timeout=20,
        )
        identity_response.raise_for_status()
        authorized_email = identity_response.json().get("email", "")
    except (requests.RequestException, ValueError) as error:
        raise SystemExit(
            "Could not verify the signed-in Google account. No credentials file was written."
        ) from error

    if authorized_email.casefold() != args.expected_email.casefold():
        try:
            requests.post(
                REVOKE_URL,
                data={"token": credentials.refresh_token},
                timeout=20,
            )
        finally:
            raise SystemExit(
                f"Signed in as {authorized_email or 'an unknown account'}, not the expected project account. "
                "The new token was revoked; sign in with the dedicated account and try again."
            )

    values = {
        "GOOGLE_DRIVE_CLIENT_ID": credentials.client_id,
        "GOOGLE_DRIVE_CLIENT_SECRET": credentials.client_secret,
        "GOOGLE_DRIVE_REFRESH_TOKEN": credentials.refresh_token,
    }
    output_path.write_text(
        "\n".join(f"{key}={value}" for key, value in values.items()) + "\n",
        encoding="utf-8",
    )

    print(f"Drive authorization saved to {output_path}")
    print("Keep this file private. Do not commit it or send its contents in chat.")
    print("Copy these values into the matching secret fields in Render, then delete this file.")


if __name__ == "__main__":
    main()
