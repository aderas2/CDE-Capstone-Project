
import logging
import json
from pathlib import Path

from Ingestion_Task.Data_Source_Connectors.s3 import (
    list_s3_objects,
    get_s3_client,
    S3_BUCKET,
)

# Project directory
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Local Bronze destination
BRONZE_PATH = PROJECT_ROOT / "Data_Lake" / "Bronze" / "S3"

# S3 datasets
SOURCE_PREFIXES = [
    "cdebite/app_events/",
    "cdebite/driver_gps_pings/",
]

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger(__name__)


def extract_s3_dataset(prefix):
    """Download S3 Parquet objects while preserving folder structure."""

    s3_client = get_s3_client()
    objects = list_s3_objects(prefix)

    downloaded = 0

    for obj in objects:
        s3_key = obj["Key"]

        # Preserve the original S3 path under the Bronze folder
        relative_path = Path(s3_key)
        local_path = BRONZE_PATH / relative_path

        local_path.parent.mkdir(parents=True, exist_ok=True)

        # Use the remote ETag, size and modification timestamp to avoid
        # skipping a changed object merely because its size is unchanged.
        metadata_path = local_path.with_suffix(
            local_path.suffix + ".s3meta.json"
        )
        remote_metadata = {
            "etag": obj.get("ETag", "").strip('"'),
            "size": obj["Size"],
            "last_modified": (
                obj["LastModified"].isoformat()
                if obj.get("LastModified") else None
            ),
        }

        if local_path.exists() and metadata_path.exists():
            try:
                saved_metadata = json.loads(
                    metadata_path.read_text(encoding="utf-8")
                )
            except (OSError, json.JSONDecodeError):
                saved_metadata = {}

            if (
                saved_metadata == remote_metadata
                and local_path.stat().st_size == obj["Size"]
            ):
                logger.info("Unchanged: %s", s3_key)
                continue

        s3_client.download_file(
            S3_BUCKET,
            s3_key,
            str(local_path),
        )

        metadata_path.write_text(
            json.dumps(remote_metadata, indent=2),
            encoding="utf-8",
        )

        downloaded += 1
        logger.info("Downloaded: %s", s3_key)

    logger.info(
        "Completed %s | Downloaded: %s | Total objects: %s",
        prefix,
        downloaded,
        len(objects),
    )


def run_s3_extraction():
    for prefix in SOURCE_PREFIXES:
        extract_s3_dataset(prefix)


if __name__ == "__main__":
    run_s3_extraction()
