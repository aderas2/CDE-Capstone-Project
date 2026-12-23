
from pathlib import Path
import pandas as pd


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

GOLD_PATH = PROJECT_ROOT / "Data_Lake" / "Gold" / "Superbase"

DATASETS = {
    "dim_users": {
        "file": "dim_users.parquet",
        "expected": 2000,
        "key": "user_id"
    },
    "dim_restaurants": {
        "file": "dim_restaurants.parquet",
        "expected": 120,
        "key": "restaurant_id"
    },
    "dim_couriers": {
        "file": "dim_couriers.parquet",
        "expected": 150,
        "key": "courier_id"
    },
    "fact_orders": {
        "file": "fact_orders.parquet",
        "expected": 15500,
        "key": "order_id"
    },
    "fact_order_items": {
        "file": "fact_order_items.parquet",
        "expected": 38754,
        "key": "order_item_id"
    },
    "fact_payments": {
        "file": "fact_payments.parquet",
        "expected": 17327,
        "key": "payment_id"
    }
}


# --------------------------------------------------
# LOAD AVAILABLE DATASETS
# --------------------------------------------------

print("VALIDATING SUPERBASE GOLD LAYER")
print("=" * 60)

frames = {}
results = []

for name, config in DATASETS.items():

    file_path = GOLD_PATH / config["file"]

    if not file_path.exists():
        print(f"\nMISSING: {name}")
        results.append({
            "dataset": name,
            "status": "MISSING",
            "records": 0,
            "issues": "Gold file not found"
        })
        continue

    df = pd.read_parquet(file_path)
    frames[name] = df

    issues = []

    if len(df) != config["expected"]:
        issues.append(
            f"Expected {config['expected']:,} records; "
            f"found {len(df):,}"
        )

    key = config["key"]

    if key not in df.columns:
        issues.append(f"Missing key column: {key}")
    else:
        if df[key].isna().any():
            issues.append("Null primary keys detected")

        if df[key].duplicated().any():
            issues.append("Duplicate primary keys detected")

    status = "PASS" if not issues else "CHECK"

    results.append({
        "dataset": name,
        "status": status,
        "records": len(df),
        "issues": "; ".join(issues) if issues else "None"
    })

    print(
        f"{name}: {status} | "
        f"{len(df):,} records"
    )


# --------------------------------------------------
# FOREIGN KEY VALIDATION
# --------------------------------------------------

print("\nFOREIGN KEY VALIDATION")
print("-" * 60)


def check_relationship(
    child_name,
    child_column,
    parent_name,
    parent_column,
    allow_null=False
):

    if child_name not in frames or parent_name not in frames:
        print(
            f"SKIPPED: {child_name}.{child_column} -> "
            f"{parent_name}.{parent_column} "
            "(dataset unavailable)"
        )
        return

    child = frames[child_name]
    parent = frames[parent_name]

    if child_column not in child.columns:
        print(f"CHECK: Missing {child_name}.{child_column}")
        return

    if parent_column not in parent.columns:
        print(f"CHECK: Missing {parent_name}.{parent_column}")
        return

    values = child[child_column]

    if allow_null:
        values = values.dropna()

    parent_keys = set(parent[parent_column].dropna())

    orphan_count = (~values.isin(parent_keys)).sum()

    status = "PASS" if orphan_count == 0 else "FAIL"

    print(
        f"{status}: {child_name}.{child_column} -> "
        f"{parent_name}.{parent_column} | "
        f"Orphans: {orphan_count:,}"
    )


check_relationship(
    "fact_orders", "user_id",
    "dim_users", "user_id"
)

check_relationship(
    "fact_orders", "restaurant_id",
    "dim_restaurants", "restaurant_id"
)

check_relationship(
    "fact_orders", "courier_id",
    "dim_couriers", "courier_id",
    allow_null=True
)

check_relationship(
    "fact_order_items", "order_id",
    "fact_orders", "order_id"
)

check_relationship(
    "fact_payments", "order_id",
    "fact_orders", "order_id"
)


# --------------------------------------------------
# FINAL VALIDATION SUMMARY
# --------------------------------------------------

print("\nGOLD LAYER VALIDATION SUMMARY")
print("=" * 60)

summary = pd.DataFrame(results)

print(summary.to_string(index=False))

print("\nValidation report saved.")

report_path = GOLD_PATH / "superbase_gold_validation.csv"

summary.to_csv(report_path, index=False)

print(f"Report: {report_path}")
print("\nSUPERBASE GOLD VALIDATION COMPLETED.")
