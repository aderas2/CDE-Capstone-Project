
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]

BRONZE_PATH = PROJECT_ROOT / "Data_Lake" / "Bronze" / "Superbase"
SILVER_PATH = PROJECT_ROOT / "Data_Lake" / "Silver" / "Superbase"

TABLES = {
    "users": "user_id",
    "restaurants": "restaurant_id",
    "orders": "order_id",
    "order_items": "order_item_id",
    "payments": "payment_id",
    "couriers": "courier_id",
}

print("\nSUPERBASE SILVER VALIDATION")
print("=" * 80)

results = []

for table, primary_key in TABLES.items():

    bronze_folder = BRONZE_PATH / table
    silver_file = SILVER_PATH / table / f"{table}.parquet"

    bronze_files = sorted(bronze_folder.glob("*.parquet"))

    print(f"\nTABLE: {table.upper()}")

    if not bronze_files:
        print("STATUS: FAIL - No Bronze file found")
        continue

    if not silver_file.exists():
        print("STATUS: FAIL - Silver file not found")
        continue

    bronze_df = pd.read_parquet(bronze_files[-1])
    silver_df = pd.read_parquet(silver_file)

    bronze_count = len(bronze_df)
    silver_count = len(silver_df)

    null_keys = silver_df[primary_key].isna().sum()
    duplicate_keys = silver_df[primary_key].duplicated().sum()

    status = (
        "PASS"
        if null_keys == 0 and duplicate_keys == 0
        else "CHECK"
    )

    results.append({
        "table": table,
        "bronze_records": bronze_count,
        "silver_records": silver_count,
        "records_removed": bronze_count - silver_count,
        "null_primary_keys": int(null_keys),
        "duplicate_primary_keys": int(duplicate_keys),
        "status": status,
    })

    print(f"Bronze records: {bronze_count:,}")
    print(f"Silver records: {silver_count:,}")
    print(f"Records removed: {bronze_count - silver_count:,}")
    print(f"Null primary keys: {null_keys:,}")
    print(f"Duplicate primary keys: {duplicate_keys:,}")
    print(f"Status: {status}")

print("\n" + "=" * 80)
print("VALIDATION SUMMARY")

if results:
    report = pd.DataFrame(results)
    print(report.to_string(index=False))

    report_path = SILVER_PATH / "superbase_silver_validation.csv"
    report.to_csv(report_path, index=False)

    print(f"\nReport saved to: {report_path}")
    print(f"Tables validated: {len(results)}")
    print(f"Passed: {(report['status'] == 'PASS').sum()}")
    print(f"Need attention: {(report['status'] == 'CHECK').sum()}")
else:
    print("No tables were validated.")
