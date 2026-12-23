
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]

BRONZE_PATH = (
    PROJECT_ROOT
    / "Data_Lake"
    / "Bronze"
    / "S3"
    / "cdebite"
    / "driver_gps_pings"
)

files = sorted(BRONZE_PATH.rglob("*.parquet"))

if not files:
    raise FileNotFoundError("No Driver GPS Pings Parquet files found.")

source_file = files[0]

print(f"Inspecting: {source_file}")

df = pd.read_parquet(source_file)

print("\nDATASET OVERVIEW")
print("=" * 60)
print(f"Rows: {len(df):,}")
print(f"Columns: {len(df.columns)}")

print("\nCOLUMN NAMES AND DATA TYPES")
print(df.dtypes.to_string())

print("\nSAMPLE RECORDS")
print(df.head(5).to_string(index=False))

print("\nNULL COUNTS")
print(df.isnull().sum().to_string())

print("\nDUPLICATE RECORDS")
print(f"Exact duplicates: {df.duplicated().sum():,}")
