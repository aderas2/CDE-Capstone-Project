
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
    / "orders"
    / "orders.parquet"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "Data_Lake"
    / "Gold"
    / "Superbase"
    / "fact_orders.parquet"
)

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# LOAD SOURCE
# --------------------------------------------------

print("BUILDING GOLD FACT_ORDERS")
print("=" * 50)

df = pd.read_parquet(SOURCE_FILE)

print(f"Silver records loaded: {len(df):,}")


# --------------------------------------------------
# VALIDATE REQUIRED COLUMNS
# --------------------------------------------------

required_columns = [
    "order_id",
    "user_id",
    "restaurant_id",
    "delivery_latitude",
    "delivery_longitude",
    "courier_id",
    "promo_code",
    "order_status",
    "subtotal_amount",
    "delivery_fee",
    "discount_amount",
    "total_amount",
    "placed_at",
    "preparing_at",
    "picked_up_at",
    "delivered_at",
    "cancelled_at",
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
# VALIDATE ORDER IDENTIFIER
# --------------------------------------------------

if df["order_id"].isna().any():
    raise ValueError("Null order IDs detected.")

if df["order_id"].duplicated().any():
    raise ValueError("Duplicate order IDs detected.")


# --------------------------------------------------
# STANDARDISE TEXT COLUMNS
# --------------------------------------------------

text_columns = [
    "order_id",
    "user_id",
    "restaurant_id",
    "courier_id",
    "promo_code",
    "order_status"
]

for column in text_columns:
    df[column] = df[column].astype("string").str.strip()

df["order_status"] = df["order_status"].str.lower()

df["promo_code"] = df["promo_code"].str.lower()


# --------------------------------------------------
# STANDARDISE TIMESTAMPS
# --------------------------------------------------

timestamp_columns = [
    "placed_at",
    "preparing_at",
    "picked_up_at",
    "delivered_at",
    "cancelled_at",
    "updated_at"
]

for column in timestamp_columns:
    df[column] = pd.to_datetime(
        df[column],
        errors="coerce",
        utc=True
    )


# --------------------------------------------------
# STANDARDISE NUMERIC COLUMNS
# --------------------------------------------------

numeric_columns = [
    "delivery_latitude",
    "delivery_longitude",
    "subtotal_amount",
    "delivery_fee",
    "discount_amount",
    "total_amount"
]

for column in numeric_columns:
    df[column] = pd.to_numeric(
        df[column],
        errors="coerce"
    )


# --------------------------------------------------
# DERIVE ORDER DATE
# --------------------------------------------------

df["order_date"] = df["placed_at"].dt.normalize()


# --------------------------------------------------
# DERIVE ORDER LIFECYCLE DURATIONS
# --------------------------------------------------

df["preparation_duration_mins"] = (
    df["preparing_at"] - df["placed_at"]
).dt.total_seconds() / 60

df["pickup_to_delivery_duration_mins"] = (
    df["delivered_at"] - df["picked_up_at"]
).dt.total_seconds() / 60

df["order_to_delivery_duration_mins"] = (
    df["delivered_at"] - df["placed_at"]
).dt.total_seconds() / 60


# --------------------------------------------------
# HANDLE INVALID NEGATIVE DURATIONS
# --------------------------------------------------

duration_columns = [
    "preparation_duration_mins",
    "pickup_to_delivery_duration_mins",
    "order_to_delivery_duration_mins"
]

negative_duration_counts = {}

for column in duration_columns:
    negative_count = (df[column] < 0).sum()

    negative_duration_counts[column] = int(
        negative_count
    )

    df.loc[df[column] < 0, column] = pd.NA


# --------------------------------------------------
# CREATE ADDITIONAL ORDER FLAGS
# --------------------------------------------------

df["is_delivered"] = (
    df["order_status"] == "delivered"
)

df["is_cancelled"] = (
    df["order_status"] == "cancelled"
)


# --------------------------------------------------
# FINAL FACT TABLE
# --------------------------------------------------

derived_columns = [
    "order_date",
    "preparation_duration_mins",
    "pickup_to_delivery_duration_mins",
    "order_to_delivery_duration_mins",
    "is_delivered",
    "is_cancelled"
]

fact_orders = df[
    required_columns + derived_columns
].copy()

fact_orders = fact_orders.sort_values(
    "placed_at",
    na_position="last"
).reset_index(drop=True)


# --------------------------------------------------
# SAVE GOLD DATASET
# --------------------------------------------------

fact_orders.to_parquet(
    OUTPUT_FILE,
    index=False,
    engine="pyarrow"
)


# --------------------------------------------------
# TRANSFORMATION SUMMARY
# --------------------------------------------------

print("\nFACT_ORDERS TRANSFORMATION SUMMARY")
print("-" * 50)

print(f"Source records: {len(df):,}")
print(f"Gold records: {len(fact_orders):,}")
print(f"Gold columns: {len(fact_orders.columns)}")

print(
    f"Unique orders: "
    f"{fact_orders['order_id'].nunique():,}"
)

print("\nOrder status distribution:")
print(
    fact_orders["order_status"]
    .value_counts(dropna=False)
    .to_string()
)

print("\nDelivery summary:")
print(
    f"Delivered orders: "
    f"{fact_orders['is_delivered'].sum():,}"
)
print(
    f"Cancelled orders: "
    f"{fact_orders['is_cancelled'].sum():,}"
)

print("\nMissing lifecycle durations:")
for column in duration_columns:
    print(
        f"{column}: "
        f"{fact_orders[column].isna().sum():,}"
    )

print("\nNegative durations set to null:")
for column, count in negative_duration_counts.items():
    print(f"{column}: {count:,}")

print(f"\nGold output: {OUTPUT_FILE}")
print("\nFACT_ORDERS transformation completed successfully.")
