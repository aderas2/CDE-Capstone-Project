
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
    / "restaurants"
    / "restaurants.parquet"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "Data_Lake"
    / "Gold"
    / "Superbase"
    / "dim_restaurants.parquet"
)

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# LOAD SOURCE
# --------------------------------------------------

print("BUILDING GOLD DIM_RESTAURANTS")
print("=" * 50)

df = pd.read_parquet(SOURCE_FILE)

print(f"Silver records loaded: {len(df):,}")


# --------------------------------------------------
# VALIDATE REQUIRED COLUMNS
# --------------------------------------------------

required_columns = [
    "restaurant_id",
    "restaurant_name",
    "cuisine_type",
    "city",
    "street_address",
    "latitude",
    "longitude",
    "avg_prep_time_mins",
    "is_active",
    "created_at",
    "updated_at"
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
    "restaurant_name",
    "cuisine_type",
    "city",
    "street_address"
]:
    df[column] = df[column].astype("string").str.strip()

df["cuisine_type"] = df["cuisine_type"].str.lower()
df["city"] = df["city"].str.title()

for column in ["created_at", "updated_at"]:
    df[column] = pd.to_datetime(
        df[column],
        errors="coerce",
        utc=True
    )


# --------------------------------------------------
# VALIDATE BUSINESS KEY
# --------------------------------------------------

if df["restaurant_id"].isna().any():
    raise ValueError("Null restaurant IDs detected.")

if df["restaurant_id"].duplicated().any():
    raise ValueError("Duplicate restaurant IDs detected.")


# --------------------------------------------------
# CREATE DIMENSION
# --------------------------------------------------

dim_restaurants = df[required_columns].copy()

dim_restaurants = dim_restaurants.sort_values(
    "restaurant_id"
).reset_index(drop=True)


# --------------------------------------------------
# SAVE GOLD DATASET
# --------------------------------------------------

dim_restaurants.to_parquet(
    OUTPUT_FILE,
    index=False,
    engine="pyarrow"
)


# --------------------------------------------------
# SUMMARY
# --------------------------------------------------

print("\nDIM_RESTAURANTS TRANSFORMATION SUMMARY")
print("-" * 50)

print(f"Source records: {len(df):,}")
print(f"Gold records: {len(dim_restaurants):,}")
print(f"Gold columns: {len(dim_restaurants.columns)}")
print(
    f"Unique restaurants: "
    f"{dim_restaurants['restaurant_id'].nunique():,}"
)

print("\nRestaurant status:")
print(
    dim_restaurants["is_active"]
    .value_counts()
    .to_string()
)

print("\nRestaurant cities:")
print(
    dim_restaurants["city"]
    .value_counts()
    .to_string()
)

print(f"\nGold output: {OUTPUT_FILE}")
print("\nDIM_RESTAURANTS transformation completed successfully.")
