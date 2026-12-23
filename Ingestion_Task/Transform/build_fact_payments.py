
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
    / "payments"
    / "payments.parquet"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "Data_Lake"
    / "Gold"
    / "Superbase"
    / "fact_payments.parquet"
)

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# LOAD SOURCE
# --------------------------------------------------

print("BUILDING GOLD FACT_PAYMENTS")
print("=" * 50)

df = pd.read_parquet(SOURCE_FILE)

print(f"Silver records loaded: {len(df):,}")


# --------------------------------------------------
# VALIDATE REQUIRED COLUMNS
# --------------------------------------------------

required_columns = [
    "payment_id",
    "order_id",
    "payment_method",
    "payment_status",
    "amount",
    "currency",
    "provider_txn_ref",
    "attempt_number",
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
# STANDARDISE DATA
# --------------------------------------------------

text_columns = [
    "payment_id",
    "order_id",
    "payment_method",
    "payment_status",
    "currency",
    "provider_txn_ref"
]

for column in text_columns:
    df[column] = df[column].astype("string").str.strip()

for column in ["payment_method", "payment_status", "currency"]:
    df[column] = df[column].str.lower()

df["amount"] = pd.to_numeric(
    df["amount"],
    errors="coerce"
)

df["attempt_number"] = pd.to_numeric(
    df["attempt_number"],
    errors="coerce"
).astype("Int64")

for column in ["created_at", "updated_at"]:
    df[column] = pd.to_datetime(
        df[column],
        errors="coerce",
        utc=True
    )


# --------------------------------------------------
# VALIDATE BUSINESS KEYS
# --------------------------------------------------

if df["payment_id"].isna().any():
    raise ValueError("Null payment IDs detected.")

if df["payment_id"].duplicated().any():
    raise ValueError("Duplicate payment IDs detected.")

if df["order_id"].isna().any():
    raise ValueError("Null order IDs detected.")


# --------------------------------------------------
# VALIDATE PAYMENT VALUES
# --------------------------------------------------

if df["amount"].isna().any():
    raise ValueError("Invalid or missing payment amounts detected.")

if (df["amount"] < 0).any():
    raise ValueError("Negative payment amounts detected.")

if df["attempt_number"].isna().any():
    raise ValueError("Missing payment attempt numbers detected.")

if (df["attempt_number"] <= 0).any():
    raise ValueError("Invalid payment attempt numbers detected.")


# --------------------------------------------------
# CREATE GOLD FACT TABLE
# --------------------------------------------------

fact_payments = df[required_columns].copy()

fact_payments = fact_payments.sort_values(
    ["order_id", "attempt_number", "created_at"]
).reset_index(drop=True)


# --------------------------------------------------
# SAVE GOLD DATASET
# --------------------------------------------------

fact_payments.to_parquet(
    OUTPUT_FILE,
    index=False,
    engine="pyarrow"
)


# --------------------------------------------------
# SUMMARY
# --------------------------------------------------

print("\nFACT_PAYMENTS TRANSFORMATION SUMMARY")
print("-" * 50)

print(f"Source records: {len(df):,}")
print(f"Gold records: {len(fact_payments):,}")
print(f"Gold columns: {len(fact_payments.columns)}")
print(
    f"Unique payments: "
    f"{fact_payments['payment_id'].nunique():,}"
)
print(
    f"Unique orders with payments: "
    f"{fact_payments['order_id'].nunique():,}"
)

print("\nPayment status distribution:")
print(
    fact_payments["payment_status"]
    .value_counts(dropna=False)
    .to_string()
)

print("\nPayment method distribution:")
print(
    fact_payments["payment_method"]
    .value_counts(dropna=False)
    .to_string()
)

print("\nPayment attempts distribution:")
print(
    fact_payments["attempt_number"]
    .value_counts()
    .sort_index()
    .to_string()
)

print(f"\nGold output: {OUTPUT_FILE}")
print("\nFACT_PAYMENTS transformation completed successfully.")
