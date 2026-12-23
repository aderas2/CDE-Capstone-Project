
from pathlib import Path
import pandas as pd
import numpy as np


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

SOURCE_FILE = (
    PROJECT_ROOT
    / "Data_Lake"
    / "Silver"
    / "Superbase"
    / "order_items"
    / "order_items.parquet"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "Data_Lake"
    / "Gold"
    / "Superbase"
    / "fact_order_items.parquet"
)

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# LOAD SOURCE
# --------------------------------------------------

print("BUILDING GOLD FACT_ORDER_ITEMS")
print("=" * 50)

df = pd.read_parquet(SOURCE_FILE)

print(f"Silver records loaded: {len(df):,}")


# --------------------------------------------------
# VALIDATE REQUIRED COLUMNS
# --------------------------------------------------

required_columns = [
    "order_item_id",
    "order_id",
    "item_name",
    "item_category",
    "quantity",
    "unit_price",
    "line_total",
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
# STANDARDISE DATA
# --------------------------------------------------

for column in [
    "order_item_id",
    "order_id",
    "item_name",
    "item_category"
]:
    df[column] = df[column].astype("string").str.strip()

df["item_category"] = df["item_category"].str.lower()

for column in ["quantity", "unit_price", "line_total"]:
    df[column] = pd.to_numeric(
        df[column],
        errors="coerce"
    )

df["created_at"] = pd.to_datetime(
    df["created_at"],
    errors="coerce",
    utc=True
)


# --------------------------------------------------
# VALIDATE BUSINESS KEY
# --------------------------------------------------

if df["order_item_id"].isna().any():
    raise ValueError("Null order_item_id values detected.")

if df["order_item_id"].duplicated().any():
    raise ValueError("Duplicate order_item_id values detected.")

if df["order_id"].isna().any():
    raise ValueError("Null order_id values detected.")


# --------------------------------------------------
# VALIDATE ITEM FINANCIALS
# --------------------------------------------------

df["calculated_line_total"] = (
    df["quantity"] * df["unit_price"]
)

df["line_total_difference"] = (
    df["line_total"] - df["calculated_line_total"]
).round(2)

tolerance = 0.01

df["line_total_check"] = np.where(
    df["line_total"].isna()
    | df["calculated_line_total"].isna(),
    "Uncheckable",
    np.where(
        df["line_total_difference"].abs() <= tolerance,
        "Valid",
        "Mismatch"
    )
)


# --------------------------------------------------
# CREATE GOLD FACT TABLE
# --------------------------------------------------

fact_order_items = df[required_columns].copy()


# --------------------------------------------------
# SAVE GOLD DATASET
# --------------------------------------------------

fact_order_items = fact_order_items.sort_values(
    "order_item_id"
).reset_index(drop=True)

fact_order_items.to_parquet(
    OUTPUT_FILE,
    index=False,
    engine="pyarrow"
)


# --------------------------------------------------
# SUMMARY
# --------------------------------------------------

print("\nFACT_ORDER_ITEMS TRANSFORMATION SUMMARY")
print("-" * 50)

print(f"Source records: {len(df):,}")
print(f"Gold records: {len(fact_order_items):,}")
print(f"Gold columns: {len(fact_order_items.columns)}")
print(
    f"Unique order items: "
    f"{fact_order_items['order_item_id'].nunique():,}"
)

print("\nLine total validation:")
print(df["line_total_check"].value_counts().to_string())

print("\nQuantity validation:")
print(f"Zero or negative quantities: {(df['quantity'] <= 0).sum():,}")

print("\nGold output:", OUTPUT_FILE)
print("\nFACT_ORDER_ITEMS transformation completed successfully.")
