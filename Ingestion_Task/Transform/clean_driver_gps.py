
from pathlib import Path
import pandas as pd


# --------------------------------------------------
# 1. DEFINE PROJECT PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

BRONZE_PATH = (
    PROJECT_ROOT
    / "Data_Lake"
    / "Bronze"
    / "S3"
    / "cdebite"
    / "driver_gps_pings"
)

SILVER_PATH = (
    PROJECT_ROOT
    / "Data_Lake"
    / "Silver"
    / "S3"
    / "Driver_GPS_Pings"
)

SILVER_PATH.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# 2. LOAD ALL BRONZE PARTITIONS
# --------------------------------------------------

bronze_files = sorted(BRONZE_PATH.glob("**/*.parquet"))

if not bronze_files:
    raise FileNotFoundError(
        f"No Parquet files found in: {BRONZE_PATH}"
    )

print(f"Bronze files found: {len(bronze_files)}")

dataframes = []

for file in bronze_files:
    df = pd.read_parquet(file)
    dataframes.append(df)
    print(f"Loaded {file.parent.name}: {len(df):,} records")

gps = pd.concat(dataframes, ignore_index=True)

original_count = len(gps)

print(f"\nTotal Bronze records: {original_count:,}")


# --------------------------------------------------
# 3. STANDARDISE COLUMN NAMES AND TEXT
# --------------------------------------------------

gps.columns = (
    gps.columns
    .str.strip()
    .str.lower()
    .str.replace(" ", "_")
)

for column in gps.select_dtypes(include=["object"]).columns:
    gps[column] = gps[column].map(
        lambda value: value.strip()
        if isinstance(value, str)
        else value
    )


# --------------------------------------------------
# 4. STANDARDISE TIMESTAMPS
# --------------------------------------------------

gps["ping_timestamp"] = pd.to_datetime(
    gps["ping_timestamp"],
    errors="coerce",
    utc=True
)

gps["received_at"] = pd.to_datetime(
    gps["received_at"],
    errors="coerce",
    utc=True
)


# --------------------------------------------------
# 5. STANDARDISE CATEGORICAL VALUES
# --------------------------------------------------

gps["courier_status"] = (
    gps["courier_status"]
    .astype("string")
    .str.lower()
)


# --------------------------------------------------
# 6. REMOVE INVALID ESSENTIAL RECORDS
# --------------------------------------------------

missing_ping_id = gps["ping_id"].isna().sum()

invalid_timestamps = (
    gps["ping_timestamp"].isna()
    | gps["received_at"].isna()
).sum()

invalid_coordinates = (
    ~gps["latitude"].between(-90, 90)
    | ~gps["longitude"].between(-180, 180)
).sum()

gps = gps.dropna(
    subset=[
        "ping_id",
        "courier_id",
        "ping_timestamp",
        "received_at",
        "latitude",
        "longitude"
    ]
)

gps = gps[
    gps["latitude"].between(-90, 90)
    & gps["longitude"].between(-180, 180)
].copy()


# --------------------------------------------------
# 7. RESOLVE DUPLICATE PING IDs
# --------------------------------------------------

gps = gps.sort_values(
    by=["received_at", "ping_timestamp"]
)

duplicate_ping_ids = gps.duplicated(
    subset=["ping_id"],
    keep="last"
).sum()

gps = gps.drop_duplicates(
    subset=["ping_id"],
    keep="last"
)


# --------------------------------------------------
# 8. SORT FINAL DATASET
# --------------------------------------------------

gps = gps.sort_values(
    by=["ping_timestamp", "courier_id"]
).reset_index(drop=True)


# --------------------------------------------------
# 9. SAVE SILVER DATASET
# --------------------------------------------------

output_file = SILVER_PATH / "driver_gps_pings.parquet"

gps.to_parquet(
    output_file,
    index=False,
    engine="pyarrow"
)


# --------------------------------------------------
# 10. TRANSFORMATION SUMMARY
# --------------------------------------------------

print("\nDRIVER GPS TRANSFORMATION SUMMARY")
print("=" * 50)

print(f"Original records: {original_count:,}")
print(f"Missing ping IDs: {missing_ping_id:,}")
print(f"Invalid timestamps: {invalid_timestamps:,}")
print(f"Invalid coordinates: {invalid_coordinates:,}")
print(f"Duplicate ping IDs resolved: {duplicate_ping_ids:,}")
print(f"Final Silver records: {len(gps):,}")
print(f"Records removed: {original_count - len(gps):,}")
print(f"Unique ping IDs: {gps['ping_id'].nunique():,}")

print(f"\nSilver output: {output_file}")

print("\nCOURIER STATUS DISTRIBUTION")
print(gps["courier_status"].value_counts(dropna=False))

print("\nDRIVER GPS Silver transformation completed.")
