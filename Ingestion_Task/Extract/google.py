
import logging
from pathlib import Path

from Ingestion_Task.Data_Source_Connectors.google import (
    get_drive_service,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]

BRONZE_PATH = (
    PROJECT_ROOT
    / "Data_Lake"
    / "Bronze"
    / "Google_Drive"
)

FOLDER_ID = "1dc3FbxkOybgJBFC2vjujCFjZPaqiPiYf"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger(__name__)


def extract_google_drive_files():
    """Download every supported Excel workbook in the shared Drive folder."""

    drive_service = get_drive_service()
    page_token = None
    files = []

    # Drive can paginate results; continue until every page is collected.
    while True:
        response = drive_service.files().list(
            q=f"'{FOLDER_ID}' in parents and trashed=false",
            fields="nextPageToken, files(id, name, mimeType, size, modifiedTime)",
            pageSize=100,
            pageToken=page_token,
            supportsAllDrives=True,
            includeItemsFromAllDrives=True,
        ).execute()

        files.extend(response.get("files", []))
        page_token = response.get("nextPageToken")

        if not page_token:
            break

    BRONZE_PATH.mkdir(parents=True, exist_ok=True)
    downloaded = 0
    skipped = 0

    for file in files:
        file_id = file["id"]
        file_name = file["name"]
        mime_type = file["mimeType"]

        if mime_type != (
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        ):
            logger.info("Skipping unsupported file: %s", file_name)
            skipped += 1
            continue

        local_path = BRONZE_PATH / file_name

        # Refresh each workbook on every run so same-size remote edits are
        # not silently missed. A later production enhancement can use Drive
        # modifiedTime plus a local manifest for change-based downloads.
        request = drive_service.files().get_media(
            fileId=file_id,
            supportsAllDrives=True,
        )

        from googleapiclient.http import MediaIoBaseDownload

        with open(local_path, "wb") as output_file:
            downloader = MediaIoBaseDownload(output_file, request)
            done = False

            while not done:
                status, done = downloader.next_chunk()

        downloaded += 1
        logger.info("Downloaded: %s", file_name)

    logger.info(
        "Google Drive extraction completed. Downloaded: %s files; skipped: %s",
        downloaded,
        skipped,
    )

    return {
        "files_found": len(files),
        "files_downloaded": downloaded,
        "files_skipped": skipped,
    }


if __name__ == "__main__":
    extract_google_drive_files()
