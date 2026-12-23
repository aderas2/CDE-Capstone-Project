
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]

SOURCE_FILE = (
    PROJECT_ROOT / "Data_Lake" / "Silver" / "S3"
    / "Driver_GPS_Pings" / "driver_gps_pings.parquet"
)

OUTPUT_FILE = (
    PROJECT_ROOT / "Data_Lake" / "Gold" / "S3"
    / "Driver_GPS_Pings" / "fact_driver_gps_pings.parquet"
)

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

print("BUILDING GOLD FACT_DRIVER_GPS_PINGS")
print("=" * 50)

# Load Silver dataset
df = pd.read_parquet(SOURCE_FILE)

print(f"Silver records loaded: {len(df):,}")

# Validate required columns
required_columns = [
    "ping_id",
    "courier_id",
    "order_id",
    "ping_timestamp",
    "received_at",
    "latitude",
    "longitude",
    "speed_kmh",
    "heading_deg",
    "accuracy_m",
    "courier_status",
    "battery_pct"
]

missing = [col for col in required_columns if col not in df.columns]

if missing:
    raise ValueError(f"Missing columns: {missing}")

# Validate primary key
if df["ping_id"].isna().any():
    raise ValueError("Null ping IDs detected.")

if df["ping_id"].duplicated().any():
    raise ValueError("Duplicate ping IDs detected.")

# Validate timestamps
if df["ping_timestamp"].isna().any():
    raise ValueError("Invalid ping timestamps detected.")

# Derive analytical date
df["ping_date"] = pd.to_datetime(
    df["ping_timestamp"], utc=True
).dt.date

# Create Gold fact table
gold_columns = required_columns + ["ping_date"]

fact_driver_gps_pings = df[gold_columns].copy()

fact_driver_gps_pings = fact_driver_gps_pings.sort_values(
    ["ping_timestamp", "ping_id"]
).reset_index(drop=True)

# Save Gold dataset
fact_driver_gps_pings.to_parquet(
    OUTPUT_FILE,
    index=False,
    engine="pyarrow"
)

# Summary
print("\nFACT_DRIVER_GPS_PINGS SUMMARY")
print("-" * 50)

print(f"Source records: {len(df):,}")
print(f"Gold records: {len(fact_driver_gps_pings):,}")
print(f"Gold columns: {len(fact_driver_gps_pings.columns)}")
print(
    f"Unique GPS pings: "
    f"{fact_driver_gps_pings['ping_id'].nunique():,}"
)

print("\nCourier status distribution:")
print(
    fact_driver_gps_pings["courier_status"]
    .value_counts()
    .to_string()
)

print("\nCourier distribution:")
print(
    fact_driver_gps_pings["courier_id"]
    .nunique()
)

print(f"\nGold output: {OUTPUT_FILE}")
print("\nFACT_DRIVER_GPS_PINGS completed successfully.")
