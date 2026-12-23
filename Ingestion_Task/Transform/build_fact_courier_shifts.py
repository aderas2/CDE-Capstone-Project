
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
    / "Google_Drive"
    / "courier_shifts_incentives"
    / "sheet1.parquet"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "Data_Lake"
    / "Gold"
    / "Google_Drive"
    / "Courier_Shifts_Incentives"
    / "fact_courier_shifts.parquet"
)

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# LOAD SOURCE
# --------------------------------------------------

print("BUILDING GOLD FACT_COURIER_SHIFTS")
print("=" * 50)

df = pd.read_parquet(SOURCE_FILE)

print(f"Silver records loaded: {len(df):,}")


# --------------------------------------------------
# VALIDATE REQUIRED COLUMNS
# --------------------------------------------------

required_columns = [
    "shift_id",
    "courier_id",
    "city",
    "vehicle_type",
    "shift_start_ts",
    "shift_end_ts",
    "base_hourly_rate",
    "peak_bonus_per_order"
]

missing = [
    col for col in required_columns
    if col not in df.columns
]

if missing:
    raise ValueError(f"Missing columns: {missing}")


# --------------------------------------------------
# VALIDATE SHIFT IDENTIFIER
# --------------------------------------------------

if df["shift_id"].isna().any():
    raise ValueError("Null shift IDs detected.")

if df["shift_id"].duplicated().any():
    raise ValueError("Duplicate shift IDs detected.")


# --------------------------------------------------
# DERIVE SHIFT METRICS
# --------------------------------------------------

df["shift_start_ts"] = pd.to_datetime(
    df["shift_start_ts"],
    errors="coerce"
)

df["shift_end_ts"] = pd.to_datetime(
    df["shift_end_ts"],
    errors="coerce"
)

df["base_hourly_rate"] = pd.to_numeric(
    df["base_hourly_rate"],
    errors="coerce"
)

df["peak_bonus_per_order"] = pd.to_numeric(
    df["peak_bonus_per_order"],
    errors="coerce"
)

if df["shift_start_ts"].isna().any():
    raise ValueError("Invalid shift start timestamps.")

if df["shift_end_ts"].isna().any():
    raise ValueError("Invalid shift end timestamps.")

if (df["shift_end_ts"] <= df["shift_start_ts"]).any():
    raise ValueError("Invalid shift duration detected.")

if df["base_hourly_rate"].isna().any():
    raise ValueError("Missing or invalid hourly rates.")

if (df["base_hourly_rate"] < 0).any():
    raise ValueError("Negative hourly rates detected.")

# Calculate shift duration
df["shift_duration_hours"] = (
    df["shift_end_ts"] - df["shift_start_ts"]
).dt.total_seconds() / 3600

# Calculate estimated scheduled base cost
df["estimated_base_shift_cost"] = (
    df["shift_duration_hours"] * df["base_hourly_rate"]
).round(2)

# Derive shift date
df["shift_date"] = df["shift_start_ts"].dt.date


# --------------------------------------------------
# CREATE GOLD FACT TABLE
# --------------------------------------------------

gold_columns = required_columns + [
    "shift_date",
    "shift_duration_hours",
    "estimated_base_shift_cost"
]

fact_courier_shifts = df[gold_columns].copy()

fact_courier_shifts = fact_courier_shifts.sort_values(
    ["shift_start_ts", "shift_id"]
).reset_index(drop=True)


# --------------------------------------------------
# SAVE GOLD DATASET
# --------------------------------------------------

fact_courier_shifts.to_parquet(
    OUTPUT_FILE,
    index=False,
    engine="pyarrow"
)


# --------------------------------------------------
# SUMMARY
# --------------------------------------------------

print("\nFACT_COURIER_SHIFTS SUMMARY")
print("-" * 50)

print(f"Source records: {len(df):,}")
print(f"Gold records: {len(fact_courier_shifts):,}")
print(f"Gold columns: {len(fact_courier_shifts.columns)}")
print(
    f"Unique shifts: "
    f"{fact_courier_shifts['shift_id'].nunique():,}"
)

print(
    f"\nTotal scheduled shift hours: "
    f"{fact_courier_shifts['shift_duration_hours'].sum():,.2f}"
)

print(
    f"Estimated base shift cost: "
    f"{fact_courier_shifts['estimated_base_shift_cost'].sum():,.2f}"
)

print("\nVehicle distribution:")
print(
    fact_courier_shifts["vehicle_type"]
    .value_counts()
    .to_string()
)

print("\nCity distribution:")
print(
    fact_courier_shifts["city"]
    .value_counts()
    .to_string()
)

print(f"\nGold output: {OUTPUT_FILE}")
print("\nFACT_COURIER_SHIFTS completed successfully.")
