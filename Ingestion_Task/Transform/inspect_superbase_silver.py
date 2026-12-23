
from pathlib import Path
import pandas as pd


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

SILVER_PATH = (
    PROJECT_ROOT
    / "Data_Lake"
    / "Silver"
    / "Superbase"
)

TABLES = [
    "users",
    "restaurants",
    "orders",
    "order_items",
    "payments",
    "couriers"
]


# --------------------------------------------------
# INSPECT SILVER TABLES
# --------------------------------------------------

print("=" * 70)
print("SUPERBASE SILVER DATASET INSPECTION")
print("=" * 70)

for table in TABLES:

    file_path = SILVER_PATH / table / f"{table}.parquet"

    print(f"\n\nTABLE: {table.upper()}")
    print("-" * 70)

    if not file_path.exists():
        print(f"FILE NOT FOUND: {file_path}")
        continue

    df = pd.read_parquet(file_path)

    print(f"Total records: {len(df):,}")
    print(f"Total columns: {len(df.columns)}")

    print("\nCOLUMN NAMES AND DATA TYPES")
    print(df.dtypes.to_string())

    print("\nNULL COUNTS")
    print(df.isnull().sum().to_string())

    print("\nSAMPLE RECORDS")
    print(df.head(3).to_string(index=False))

print("\n\nSuperbase Silver inspection completed.")
