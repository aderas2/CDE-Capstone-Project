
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
    / "users"
    / "users.parquet"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "Data_Lake"
    / "Gold"
    / "Superbase"
    / "dim_users.parquet"
)

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# LOAD SILVER DATA
# --------------------------------------------------

print("BUILDING GOLD DIM_USERS")
print("=" * 50)

if not SOURCE_FILE.exists():
    raise FileNotFoundError(
        f"Users Silver file not found: {SOURCE_FILE}"
    )

df = pd.read_parquet(SOURCE_FILE)

print(f"Silver records loaded: {len(df):,}")


# --------------------------------------------------
# VALIDATE SOURCE STRUCTURE
# --------------------------------------------------

required_columns = [
    "user_id",
    "city",
    "signup_at",
    "account_status",
    "updated_at"
]

missing_columns = [
    column
    for column in required_columns
    if column not in df.columns
]

if missing_columns:
    raise ValueError(
        f"Missing required columns: {missing_columns}"
    )


# --------------------------------------------------
# STANDARDISE DIMENSION ATTRIBUTES
# --------------------------------------------------

df["city"] = df["city"].astype("string").str.strip()

df["account_status"] = (
    df["account_status"]
    .astype("string")
    .str.strip()
    .str.lower()
)

df["signup_at"] = pd.to_datetime(
    df["signup_at"],
    errors="coerce",
    utc=True
)

df["updated_at"] = pd.to_datetime(
    df["updated_at"],
    errors="coerce",
    utc=True
)


# --------------------------------------------------
# VALIDATE BUSINESS KEY
# --------------------------------------------------

if df["user_id"].isna().any():
    raise ValueError("Null user_id values detected.")

if df["user_id"].duplicated().any():
    raise ValueError("Duplicate user_id values detected.")


# --------------------------------------------------
# CREATE GOLD DIMENSION
# --------------------------------------------------

dim_users = df[
    [
        "user_id",
        "city",
        "signup_at",
        "account_status",
        "updated_at"
    ]
].copy()

dim_users["signup_date"] = (
    dim_users["signup_at"].dt.date
)

dim_users = dim_users[
    [
        "user_id",
        "city",
        "signup_at",
        "signup_date",
        "account_status",
        "updated_at"
    ]
]


# --------------------------------------------------
# FINAL VALIDATION
# --------------------------------------------------

if dim_users["user_id"].duplicated().any():
    raise ValueError("Gold dimension contains duplicate user IDs.")

if dim_users["user_id"].isna().any():
    raise ValueError("Gold dimension contains null user IDs.")

dim_users = dim_users.sort_values(
    "user_id"
).reset_index(drop=True)


# --------------------------------------------------
# SAVE GOLD DATASET
# --------------------------------------------------

dim_users.to_parquet(
    OUTPUT_FILE,
    index=False,
    engine="pyarrow"
)


# --------------------------------------------------
# SUMMARY
# --------------------------------------------------

print("\nDIM_USERS TRANSFORMATION SUMMARY")
print("-" * 50)

print(f"Source records: {len(df):,}")
print(f"Gold records: {len(dim_users):,}")
print(f"Gold columns: {len(dim_users.columns)}")
print(f"Unique users: {dim_users['user_id'].nunique():,}")

print("\nAccount status distribution:")
print(dim_users["account_status"].value_counts().to_string())

print("\nCustomer city distribution:")
print(dim_users["city"].value_counts().to_string())

print(f"\nGold output: {OUTPUT_FILE}")

print("\nDIM_USERS transformation completed successfully.")
