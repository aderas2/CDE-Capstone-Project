
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]

BRONZE_PATH = (
    PROJECT_ROOT
    / "Data_Lake"
    / "Bronze"
    / "S3"
    / "cdebite"
    / "app_events"
)

SILVER_PATH = (
    PROJECT_ROOT
    / "Data_Lake"
    / "Silver"
    / "S3"
    / "App_Events"
)

SILVER_PATH.mkdir(parents=True, exist_ok=True)

# Locate all daily Bronze Parquet partitions
files = sorted(BRONZE_PATH.rglob("*.parquet"))

if not files:
    raise FileNotFoundError("No App Events Bronze files found.")

print(f"Bronze files found: {len(files)}")

# Read all daily partitions
dataframes = []

for file_path in files:
    df = pd.read_parquet(file_path)
    dataframes.append(df)

    print(f"Loaded {file_path.parent.name}: {len(df):,} records")

# Combine all partitions
df = pd.concat(dataframes, ignore_index=True)

original_count = len(df)

print(f"\nTotal Bronze records: {original_count:,}")

# Standardise column names
df.columns = [
    column.strip().lower().replace(" ", "_")
    for column in df.columns
]

# Check required columns
required_columns = [
    "event_id",
    "event_name",
    "event_timestamp",
    "ingested_at"
]

missing_columns = [
    column for column in required_columns
    if column not in df.columns
]

if missing_columns:
    raise ValueError(f"Missing required columns: {missing_columns}")

# Standardise text values without changing structured properties
for column in df.select_dtypes(include=["object", "string"]).columns:
    df[column] = df[column].apply(
        lambda value: value.strip() if isinstance(value, str) else value
    )

# Standardise event names and categorical values
for column in ["event_name", "device_platform", "promo_code"]:
    if column in df.columns:
        df[column] = df[column].apply(
            lambda value: value.lower() if isinstance(value, str) else value
        )

# Standardise timestamps to UTC
df["event_timestamp"] = pd.to_datetime(
    df["event_timestamp"],
    errors="coerce",
    utc=True
)

df["ingested_at"] = pd.to_datetime(
    df["ingested_at"],
    errors="coerce",
    utc=True
)

# Remove records without an event ID
missing_event_ids = df["event_id"].isna().sum()
df = df.dropna(subset=["event_id"])

# Remove records with invalid event timestamps
invalid_timestamps = df["event_timestamp"].isna().sum()
df = df.dropna(subset=["event_timestamp"])

# Deduplicate using event_id.
# When duplicate events exist, retain the latest ingested record.
df = df.sort_values(
    "ingested_at",
    na_position="first"
)

duplicate_events = df["event_id"].duplicated().sum()

df = df.drop_duplicates(
    subset=["event_id"],
    keep="last"
)

# Reset index
df = df.reset_index(drop=True)

# Save Silver output
output_file = SILVER_PATH / "app_events.parquet"

df.to_parquet(
    output_file,
    index=False,
    engine="pyarrow"
)

print("\nAPP EVENTS TRANSFORMATION SUMMARY")
print("=" * 55)
print(f"Original records: {original_count:,}")
print(f"Missing event IDs removed: {missing_event_ids:,}")
print(f"Invalid timestamps removed: {invalid_timestamps:,}")
print(f"Duplicate event IDs resolved: {duplicate_events:,}")
print(f"Final Silver records: {len(df):,}")
print(f"Records removed: {original_count - len(df):,}")
print(f"Unique event IDs: {df['event_id'].nunique():,}")
print(f"Silver output: {output_file}")

print("\nTOP 10 EVENT TYPES")
print(df["event_name"].value_counts().head(10).to_string())

print("\nApp Events Silver transformation completed.")
