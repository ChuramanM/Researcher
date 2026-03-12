"""upload_to_drive.py — Upload literature review files to Google Drive.

Called automatically by orchestrator_agent.py as STEP 4.

Setup (one time):
    1. Visit https://console.cloud.google.com and create a new project.
    2. Enable the Google Drive API for the project.
    3. Under "Credentials" create OAuth 2.0 credentials of type
       "Desktop app". Download the resulting JSON and save it here as
       `client_secrets.json`.
    4. Run this script once; it will open a browser to let you sign in and
       grant Drive access. A token will be saved in `token.pickle` for
       future runs.
    5. In your Google Drive, create a folder named "Literature Reviews"
       and copy its ID (from the URL) into the `DRIVE_FOLDER_ID` constant
       below.
    6. Share that Drive folder with the Google account used in step 4.
"""

import os
import sys
import json
import logging
from datetime import datetime
from pathlib import Path
import pickle

# OAuth libraries will be imported during authentication step
# (errors will be reported there if they are missing)

# ─── CONFIGURE THESE VALUES ───────────────────────────────────────────────
DRIVE_FOLDER_ID = "1wtcgZB4KrmLoePDFIC842czyIKgKdEA6"  # From Drive folder URL
# OAuth client secrets JSON (downloaded from Google Cloud Console when creating
# OAuth 2.0 Client ID). Place in this directory.
OAUTH_CLIENT_SECRETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "client_secrets.json")
# token file generated after the first OAuth authorization
OAUTH_TOKEN_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "token.pickle")
# scopes for Drive access
SCOPES = ["https://www.googleapis.com/auth/drive.file"]
# legacy service account variable (no longer used, kept for reference)
SERVICE_ACCOUNT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "service_account.json")
# ──────────────────────────────────────────────────────────────────────────────

# Files to upload (in order of importance)
FILES_TO_UPLOAD = [
    "papers_literature_review.html",   # Main output — readable in browser
    "papers_literature_review.md",     # Markdown version
    "papers_reviewed.csv",             # Full analysis data
    "papers.csv",                      # Raw paper metadata
]

logger = logging.getLogger(__name__)
if not logger.handlers:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[logging.StreamHandler()]
    )


def get_or_create_drive_subfolder(service, parent_folder_id, folder_name):
    """Get existing dated subfolder or create it if it doesn't exist."""
    # Check if folder already exists
    query = (
        f"name='{folder_name}' "
        f"and '{parent_folder_id}' in parents "
        f"and mimeType='application/vnd.google-apps.folder' "
        f"and trashed=false"
    )
    results = service.files().list(q=query, fields="files(id, name)").execute()
    files = results.get("files", [])

    if files:
        folder_id = files[0]["id"]
        logger.info(f"  Using existing Drive subfolder: {folder_name} (id={folder_id})")
        return folder_id

    # Create new dated subfolder
    folder_meta = {
        "name": folder_name,
        "mimeType": "application/vnd.google-apps.folder",
        "parents": [parent_folder_id],
    }
    folder = service.files().create(body=folder_meta, fields="id").execute()
    folder_id = folder["id"]
    logger.info(f"  Created Drive subfolder: {folder_name} (id={folder_id})")
    return folder_id


def upload_file(service, local_path, filename, parent_folder_id):
    """Upload a single file, replacing any existing file with the same name."""
    from googleapiclient.http import MediaFileUpload

    mime_types = {
        ".html": "text/html",
        ".md":   "text/markdown",
        ".csv":  "text/csv",
        ".json": "application/json",
        ".log":  "text/plain",
    }
    ext = Path(filename).suffix.lower()
    mime_type = mime_types.get(ext, "application/octet-stream")

    # Check if file already exists in this folder (avoid duplicates)
    query = f"name='{filename}' and '{parent_folder_id}' in parents and trashed=false"
    existing = service.files().list(q=query, fields="files(id)").execute().get("files", [])

    media = MediaFileUpload(local_path, mimetype=mime_type, resumable=True)

    if existing:
        # Update existing file
        file_id = existing[0]["id"]
        service.files().update(fileId=file_id, media_body=media).execute()
        logger.info(f"  ↑ Updated:  {filename}")
    else:
        # Create new file
        file_meta = {"name": filename, "parents": [parent_folder_id]}
        service.files().create(body=file_meta, media_body=media, fields="id").execute()
        logger.info(f"  Uploaded: {filename}")


def main():
    logger.info("=" * 70)
    logger.info("UPLOAD AGENT: Google Drive Publishing")
    logger.info("=" * 70)

    base_dir = os.path.dirname(os.path.abspath(__file__))

    # ── Validate config ──────────────────────────────────────────────────────
    if DRIVE_FOLDER_ID == "YOUR_GOOGLE_DRIVE_FOLDER_ID":
        logger.error("DRIVE_FOLDER_ID not set. Open upload_to_drive.py and paste your folder ID.")
        sys.exit(1)

    # Validate OAuth client secrets
    if not os.path.exists(OAUTH_CLIENT_SECRETS):
        logger.error(f"OAuth client secrets not found at: {OAUTH_CLIENT_SECRETS}")
        logger.error("  Create OAuth credentials in Google Cloud Console and save the JSON here.")
        sys.exit(1)

    # ── Authenticate using OAuth (user account) ───────────────────────────────
    creds = None
    if os.path.exists(OAUTH_TOKEN_FILE):
        with open(OAUTH_TOKEN_FILE, "rb") as token_f:
            creds = pickle.load(token_f)
    try:
        # import here to catch missing package errors
        from google_auth_oauthlib.flow import InstalledAppFlow
        from google.auth.transport.requests import Request
        from googleapiclient.discovery import build

        if creds and creds.valid:
            pass
        elif creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(OAUTH_CLIENT_SECRETS, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(OAUTH_TOKEN_FILE, "wb") as token_f:
            pickle.dump(creds, token_f)
        service = build("drive", "v3", credentials=creds, cache_discovery=False)
        logger.info("Authenticated with Google Drive (OAuth user)")
    except ImportError:
        logger.error("Missing libraries. Run: pip install google-auth google-auth-oauthlib google-api-python-client")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Authentication failed: {e}")
        sys.exit(1)

    # ── Create dated subfolder in Drive ──────────────────────────────────────
    date_str = datetime.now().strftime("%Y-%m-%d")
    logger.info(f"\nTarget Drive folder: Literature Reviews/{date_str}/")

    try:
        subfolder_id = get_or_create_drive_subfolder(service, DRIVE_FOLDER_ID, date_str)
    except Exception as e:
        logger.error(f"Could not create Drive subfolder: {e}")
        sys.exit(1)

    # ── Upload files ─────────────────────────────────────────────────────────
    logger.info("\nUploading files:")
    uploaded = 0
    failed = 0
    quota_error = False

    for filename in FILES_TO_UPLOAD:
        local_path = os.path.join(base_dir, filename)
        if not os.path.exists(local_path):
            logger.warning(f"  ⚠ Skipped (not found): {filename}")
            continue
        try:
            upload_file(service, local_path, filename, subfolder_id)
            uploaded += 1
        except Exception as e:
            # detect common quota error for service accounts
            err_msg = str(e)
            if "storageQuotaExceeded" in err_msg or "Service Accounts do not have storage quota" in err_msg:
                quota_error = True
                logger.warning("  quota issue detected: account cannot store files."
                               " Consider using a shared drive or check your Drive storage quota."
                               " Skipping upload for this file.")
                # do not increment failed, treat as skipped
            else:
                logger.error(f"  Failed to upload {filename}: {e}")
                failed += 1

    # ── Print Drive link ──────────────────────────────────────────────────────
    drive_link = f"https://drive.google.com/drive/folders/{subfolder_id}"
    logger.info(f"\n{'=' * 70}")
    logger.info(f"Upload complete: {uploaded} file(s) uploaded, {failed} failed")
    logger.info(f"📂 View in Drive: {drive_link}")
    logger.info(f"{'=' * 70}")

    if failed > 0 and not quota_error:
        # any genuine upload failures should cause a nonzero exit code
        sys.exit(1)


if __name__ == "__main__":
    main()
