
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]

BRONZE_PATH = (
    PROJECT_ROOT
    / "Data_Lake"
    / "Bronze"
    / "Superbase"
    / "orders"
)

SILVER_PATH = (
    PROJECT_ROOT
    / "Data_Lake"
    / "Silver"
    / "Superbase"
    / "orders"
)

SILVER_PATH.mkdir(parents=True, exist_ok=True)

# Locate the latest Bronze extract
files = sorted(BRONZE_PATH.glob("*.parquet"))

if not files:
    raise FileNotFoundError(
        f"No Bronze orders Parquet file found in: {BRONZE_PATH}"
    )

source_file = files[-1]

print(f"Reading: {source_file.name}")

df = pd.read_parquet(source_file)

original_count = len(df)

print(f"Original records: {original_count:,}")

# Standardise column names
df.columns = [
    column.strip().lower().replace(" ", "_")
    for column in df.columns
]

# Remove exact duplicate records
df = df.drop_duplicates()

# Standardise text fields
for column in df.select_dtypes(include=["object", "string"]).columns:
    df[column] = df[column].apply(
        lambda value: value.strip() if isinstance(value, str) else value
    )

# Remove records without an order ID
df = df.dropna(subset=["order_id"])

# Remove duplicate order IDs
df = df.drop_duplicates(subset=["order_id"], keep="last")

# Standardise order status
if "order_status" in df.columns:
    df["order_status"] = df["order_status"].str.lower()

# Save Silver output
output_file = SILVER_PATH / "orders.parquet"

df.to_parquet(
    output_file,
    index=False,
    engine="pyarrow"
)

print(f"Clean records: {len(df):,}")
print(f"Records removed: {original_count - len(df):,}")
print(f"Silver output: {output_file}")
print("Orders Silver transformation completed.")

# Display order status distribution
if "order_status" in df.columns:
    print("\nORDER STATUS DISTRIBUTION")
    print(df["order_status"].value_counts(dropna=False).to_string())
