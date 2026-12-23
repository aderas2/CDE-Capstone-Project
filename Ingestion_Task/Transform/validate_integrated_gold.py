
from pathlib import Path
import pandas as pd


# ============================================================
# CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]
GOLD = PROJECT_ROOT / "Data_Lake" / "Gold"

EXPECTED_DATASETS = {
    "dim_users": ("Superbase/dim_users.parquet", 2000, "user_id"),
    "dim_restaurants": ("Superbase/dim_restaurants.parquet", 120, "restaurant_id"),
    "dim_couriers": ("Superbase/dim_couriers.parquet", 150, "courier_id"),
    "fact_orders": ("Superbase/fact_orders.parquet", 15500, "order_id"),
    "fact_order_items": ("Superbase/fact_order_items.parquet", 38754, "order_item_id"),
    "fact_payments": ("Superbase/fact_payments.parquet", 17327, "payment_id"),
    "fact_app_events": ("S3/App_Events/fact_app_events.parquet", 77490, "event_id"),
    "fact_driver_gps_pings": ("S3/Driver_GPS_Pings/fact_driver_gps_pings.parquet", 79241, "ping_id"),
    "fact_courier_shifts": ("Google_Drive/Courier_Shifts_Incentives/fact_courier_shifts.parquet", 3472, "shift_id"),
    "dim_marketing_campaigns": ("Google_Drive/Marketing_Campaigns_Promos/dim_marketing_campaigns.parquet", 5, "campaign_promo_id"),
    "fact_restaurant_commission_contracts": ("Google_Drive/Restaurant_Commission_Contracts/fact_restaurant_commission_contracts.parquet", 240, "contract_id"),
    "fact_support_refunds_disputes": ("Google_Drive/Support_Refunds_Disputes/fact_support_refunds_disputes.parquet", 662, "ticket_id"),
    "fact_order_financials": ("Integrated_Analytics/fact_order_financials.parquet", 15500, "order_id"),
}


# ============================================================
# VALIDATION FUNCTIONS
# ============================================================

results = []


def record_result(check, passed, details):
    results.append({
        "check": check,
        "status": "PASS" if passed else "FAIL",
        "details": str(details)
    })


def load_dataset(name, relative_path):
    path = GOLD / relative_path

    if not path.exists():
        record_result(
            f"{name} availability",
            False,
            f"Missing file: {path}"
        )
        return None

    df = pd.read_parquet(path)

    record_result(
        f"{name} availability",
        True,
        f"{len(df):,} records loaded"
    )

    return df


# ============================================================
# 1. DATASET AVAILABILITY AND RECORD COUNTS
# ============================================================

print("\nINTEGRATED GOLD VALIDATION")
print("=" * 70)

datasets = {}

for name, (relative_path, expected_rows, primary_key) in EXPECTED_DATASETS.items():

    df = load_dataset(name, relative_path)

    if df is None:
        continue

    datasets[name] = df

    record_result(
        f"{name} record count",
        len(df) == expected_rows,
        f"Actual: {len(df):,} | Expected: {expected_rows:,}"
    )

    if primary_key not in df.columns:
        record_result(
            f"{name} primary key",
            False,
            f"Missing column: {primary_key}"
        )
        continue

    unique = df[primary_key].is_unique
    no_nulls = df[primary_key].notna().all()

    record_result(
        f"{name} primary key uniqueness",
        unique and no_nulls,
        f"Unique: {unique} | No nulls: {no_nulls}"
    )


# ============================================================
# 2. ORDER FINANCIAL VALIDATION
# ============================================================

if "fact_order_financials" in datasets:

    financials = datasets["fact_order_financials"]

    required_columns = [
        "total_amount",
        "successful_payment_amount",
        "has_successful_payment",
        "payment_reconciliation_difference",
        "order_value_reconciliation_difference",
        "contract_id",
        "estimated_restaurant_commission",
        "approved_refund_amount",
        "pending_refund_amount",
    ]

    missing = [
        col for col in required_columns
        if col not in financials.columns
    ]

    record_result(
        "Financial dataset required columns",
        len(missing) == 0,
        f"Missing columns: {missing}"
    )

    if not missing:

        payment_diff = (
            financials["has_successful_payment"]
            & (
                financials["payment_reconciliation_difference"].abs()
                > 0.01
            )
        ).sum()

        record_result(
            "Successful payment reconciliation",
            payment_diff == 0,
            f"Payment differences: {payment_diff}"
        )

        order_diff = (
            financials["order_value_reconciliation_difference"].abs()
            > 0.01
        ).sum()

        record_result(
            "Order value calculation",
            order_diff == 0,
            f"Calculation differences: {order_diff}"
        )

        missing_contracts = financials["contract_id"].isna().sum()

        record_result(
            "Restaurant contract assignment",
            missing_contracts == 0,
            f"Missing contracts: {missing_contracts}"
        )

        print("\nFINANCIAL SUMMARY")
        print("-" * 70)

        print(
            "Successful payments:",
            round(financials["successful_payment_amount"].sum(), 2)
        )

        print(
            "Estimated commission:",
            round(financials["estimated_restaurant_commission"].sum(), 2)
        )

        print(
            "Approved refunds:",
            round(financials["approved_refund_amount"].sum(), 2)
        )

        print(
            "Pending refunds:",
            round(financials["pending_refund_amount"].sum(), 2)
        )


# ============================================================
# 3. CROSS-DATASET RELATIONSHIP VALIDATION
# ============================================================

if all(
    name in datasets
    for name in ["fact_orders", "dim_users", "dim_restaurants", "dim_couriers"]
):

    orders = datasets["fact_orders"]

    checks = [
        (
            "Order-to-user relationship",
            orders["user_id"].isin(
                datasets["dim_users"]["user_id"]
            ).all()
        ),
        (
            "Order-to-restaurant relationship",
            orders["restaurant_id"].isin(
                datasets["dim_restaurants"]["restaurant_id"]
            ).all()
        ),
        (
            "Order-to-courier relationship",
            orders.loc[
                orders["courier_id"].notna(), "courier_id"
            ].isin(
                datasets["dim_couriers"]["courier_id"]
            ).all()
        ),
    ]

    for name, passed in checks:
        record_result(name, passed, "Relationship check completed")


# ============================================================
# 4. FINAL VALIDATION REPORT
# ============================================================

report = pd.DataFrame(results)

print("\nVALIDATION RESULTS")
print("=" * 70)

print(report.to_string(index=False))

passed = (report["status"] == "PASS").sum()
failed = (report["status"] == "FAIL").sum()

print("\nFINAL SUMMARY")
print("-" * 70)
print(f"Total checks: {len(report)}")
print(f"Passed: {passed}")
print(f"Failed: {failed}")

report_path = GOLD / "integrated_gold_validation_report.csv"
report.to_csv(report_path, index=False)

print(f"\nValidation report saved: {report_path}")

if failed:
    print("\nVALIDATION COMPLETED WITH FAILURES.")
else:
    print("\nALL INTEGRATED GOLD VALIDATIONS PASSED.")
