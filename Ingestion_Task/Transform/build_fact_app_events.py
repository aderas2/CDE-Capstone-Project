
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]

SOURCE_FILE = (
    PROJECT_ROOT / "Data_Lake" / "Silver" / "S3"
    / "App_Events" / "app_events.parquet"
)

OUTPUT_FILE = (
    PROJECT_ROOT / "Data_Lake" / "Gold" / "S3"
    / "App_Events" / "fact_app_events.parquet"
)

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

print("BUILDING GOLD FACT_APP_EVENTS")
print("=" * 50)

# Load Silver data
df = pd.read_parquet(SOURCE_FILE)

print(f"Silver records loaded: {len(df):,}")

# Validate required columns
required_columns = [
    "event_id",
    "session_id",
    "user_id",
    "order_id",
    "restaurant_id",
    "event_name",
    "event_timestamp",
    "ingested_at",
    "promo_code",
    "device_platform",
    "app_version",
    "city",
    "event_properties"
]

missing = [col for col in required_columns if col not in df.columns]

if missing:
    raise ValueError(f"Missing columns: {missing}")

# Validate event key
if df["event_id"].isna().any():
    raise ValueError("Null event IDs detected.")

if df["event_id"].duplicated().any():
    raise ValueError("Duplicate event IDs detected.")

# Validate timestamps
if df["event_timestamp"].isna().any():
    raise ValueError("Invalid event timestamps detected.")

# Derive event date
df["event_date"] = pd.to_datetime(
    df["event_timestamp"], utc=True
).dt.date

# Create Gold dataset
gold_columns = required_columns + ["event_date"]

fact_app_events = df[gold_columns].copy()

fact_app_events = fact_app_events.sort_values(
    ["event_timestamp", "event_id"]
).reset_index(drop=True)

# Save Gold dataset
fact_app_events.to_parquet(
    OUTPUT_FILE,
    index=False,
    engine="pyarrow"
)

# Summary
print("\nFACT_APP_EVENTS SUMMARY")
print("-" * 50)

print(f"Source records: {len(df):,}")
print(f"Gold records: {len(fact_app_events):,}")
print(f"Gold columns: {len(fact_app_events.columns)}")
print(f"Unique events: {fact_app_events['event_id'].nunique():,}")

print("\nEvent distribution:")
print(fact_app_events["event_name"].value_counts().to_string())

print(f"\nGold output: {OUTPUT_FILE}")
print("\nFACT_APP_EVENTS completed successfully.")
