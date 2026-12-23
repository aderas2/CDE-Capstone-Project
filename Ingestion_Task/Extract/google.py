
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

    drive_service = get_drive_service()

    response = drive_service.files().list(
        q=f"'{FOLDER_ID}' in parents and trashed=false",
        fields="nextPageToken, files(id, name, mimeType)",
        pageSize=100,
        supportsAllDrives=True,
        includeItemsFromAllDrives=True,
    ).execute()

    files = response.get("files", [])

    downloaded = 0

    for file in files:

        file_id = file["id"]
        file_name = file["name"]
        mime_type = file["mimeType"]

        if mime_type != (
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        ):
            logger.info("Skipping unsupported file: %s", file_name)
            continue

        local_path = BRONZE_PATH / file_name

        BRONZE_PATH.mkdir(parents=True, exist_ok=True)

        request = drive_service.files().get_media(
            fileId=file_id,
            supportsAllDrives=True,
        )

        from googleapiclient.http import MediaIoBaseDownload
        import io

        with open(local_path, "wb") as output_file:
            downloader = MediaIoBaseDownload(
                output_file,
                request,
            )

            done = False

            while not done:
                status, done = downloader.next_chunk()

        downloaded += 1

        logger.info("Downloaded: %s", file_name)

    logger.info(
        "Google Drive extraction completed. Downloaded: %s files",
        downloaded,
    )


if __name__ == "__main__":
    extract_google_drive_files()
