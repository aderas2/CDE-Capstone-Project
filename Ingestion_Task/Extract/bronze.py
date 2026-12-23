
import logging
from pathlib import Path
from datetime import datetime, timezone
from uuid import UUID

from Ingestion_Task.Extract.superbase import extract_table


# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Bronze storage directory
BRONZE_PATH = PROJECT_ROOT / "Data_Lake" / "Bronze" / "superbase"

# Source database schema
SOURCE_SCHEMA = "cde_capstone_project"

# Source tables
SOURCE_TABLES = [
    "users",
    "restaurants",
    "orders",
    "order_items",
    "payments",
    "couriers"
]

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)


def load_to_bronze():

    extraction_time = datetime.now(timezone.utc).strftime(
        "%Y%m%dT%H%M%SZ"
    )

    for table in SOURCE_TABLES:

        logger.info("Starting extraction: %s", table)

        df = extract_table(SOURCE_SCHEMA, table)

        # Convert UUID objects to strings for Parquet compatibility
        for column in df.select_dtypes(include=["object"]).columns:
            df[column] = df[column].map(
                lambda value: str(value) if isinstance(value, UUID) else value
            )

        table_path = BRONZE_PATH / table
        table_path.mkdir(parents=True, exist_ok=True)

        file_path = table_path / f"{table}_{extraction_time}.parquet"

        df.to_parquet(
            file_path,
            engine="pyarrow",
            index=False
        )

        logger.info(
            "Saved %s records to %s",
            len(df),
            file_path
        )

    logger.info("Bronze ingestion completed successfully.")


if __name__ == "__main__":
    load_to_bronze()
