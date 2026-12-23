
from pathlib import Path
import pandas as pd


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

SOURCE_FILE = (
    PROJECT_ROOT
    / "Data_Lake"
    / "Silver"
    / "Superbase"
    / "couriers"
    / "couriers.parquet"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "Data_Lake"
    / "Gold"
    / "Superbase"
    / "dim_couriers.parquet"
)

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# LOAD SOURCE
# --------------------------------------------------

print("BUILDING GOLD DIM_COURIERS")
print("=" * 50)

df = pd.read_parquet(SOURCE_FILE)

print(f"Silver records loaded: {len(df):,}")


# --------------------------------------------------
# VALIDATE REQUIRED COLUMNS
# --------------------------------------------------

required_columns = [
    "courier_id",
    "full_name",
    "phone_number",
    "city",
    "vehicle_type",
    "created_at"
]

missing_columns = [
    col for col in required_columns
    if col not in df.columns
]

if missing_columns:
    raise ValueError(
        f"Missing required columns: {missing_columns}"
    )


# --------------------------------------------------
# STANDARDISE ATTRIBUTES
# --------------------------------------------------

for column in [
    "full_name",
    "phone_number",
    "city",
    "vehicle_type"
]:
    df[column] = df[column].astype("string").str.strip()

df["city"] = df["city"].str.title()
df["vehicle_type"] = df["vehicle_type"].str.lower()

df["created_at"] = pd.to_datetime(
    df["created_at"],
    errors="coerce",
    utc=True
)


# --------------------------------------------------
# VALIDATE BUSINESS KEY
# --------------------------------------------------

if df["courier_id"].isna().any():
    raise ValueError("Null courier IDs detected.")

if df["courier_id"].duplicated().any():
    raise ValueError("Duplicate courier IDs detected.")


# --------------------------------------------------
# CREATE GOLD DIMENSION
# --------------------------------------------------

dim_couriers = df[required_columns].copy()

dim_couriers = dim_couriers.sort_values(
    "courier_id"
).reset_index(drop=True)


# --------------------------------------------------
# SAVE GOLD DATASET
# --------------------------------------------------

dim_couriers.to_parquet(
    OUTPUT_FILE,
    index=False,
    engine="pyarrow"
)


# --------------------------------------------------
# SUMMARY
# --------------------------------------------------

print("\nDIM_COURIERS TRANSFORMATION SUMMARY")
print("-" * 50)

print(f"Source records: {len(df):,}")
print(f"Gold records: {len(dim_couriers):,}")
print(f"Gold columns: {len(dim_couriers.columns)}")
print(
    f"Unique couriers: "
    f"{dim_couriers['courier_id'].nunique():,}"
)

print("\nCourier vehicle distribution:")
print(
    dim_couriers["vehicle_type"]
    .value_counts()
    .to_string()
)

print("\nCourier city distribution:")
print(
    dim_couriers["city"]
    .value_counts()
    .to_string()
)

print(f"\nGold output: {OUTPUT_FILE}")
print("\nDIM_COURIERS transformation completed successfully.")
