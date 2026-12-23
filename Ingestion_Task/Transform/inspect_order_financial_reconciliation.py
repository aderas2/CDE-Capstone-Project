
from pathlib import Path
import pandas as pd


# ============================================================
# CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]
GOLD_PATH = PROJECT_ROOT / "Data_Lake" / "Gold"

ORDERS_FILE = GOLD_PATH / "Superbase" / "fact_orders.parquet"
PAYMENTS_FILE = GOLD_PATH / "Superbase" / "fact_payments.parquet"
REFUNDS_FILE = (
    GOLD_PATH
    / "Google_Drive"
    / "Support_Refunds_Disputes"
    / "fact_support_refunds_disputes.parquet"
)


# ============================================================
# LOAD DATASETS
# ============================================================

def main():

    print("\nORDER FINANCIAL RECONCILIATION")
    print("=" * 65)

    orders = pd.read_parquet(ORDERS_FILE)
    payments = pd.read_parquet(PAYMENTS_FILE)
    refunds = pd.read_parquet(REFUNDS_FILE)

    # ========================================================
    # 1. AGGREGATE PAYMENTS BY ORDER
    # ========================================================

    print("\n1. PAYMENT AGGREGATION")
    print("-" * 65)

    payment_summary = (
        payments.groupby(
            ["order_id", "payment_status"],
            as_index=False
        )
        .agg(
            payment_records=("payment_id", "count"),
            payment_amount=("amount", "sum")
        )
    )

    payment_pivot = payment_summary.pivot(
        index="order_id",
        columns="payment_status",
        values=["payment_records", "payment_amount"]
    )

    payment_pivot.columns = [
        f"{metric}_{status}"
        for metric, status in payment_pivot.columns
    ]

    payment_pivot = payment_pivot.reset_index()

    financials = orders[
        [
            "order_id",
            "order_status",
            "total_amount",
            "subtotal_amount",
            "delivery_fee",
            "discount_amount"
        ]
    ].merge(
        payment_pivot,
        on="order_id",
        how="left"
    )

    numeric_columns = [
        column for column in financials.columns
        if column.startswith(("payment_records_", "payment_amount_"))
    ]

    financials[numeric_columns] = (
        financials[numeric_columns].fillna(0)
    )

    # ========================================================
    # 2. SUCCESSFUL PAYMENT CHECKS
    # ========================================================

    print("\n2. SUCCESSFUL PAYMENT RECONCILIATION")
    print("-" * 65)

    if "payment_amount_succeeded" not in financials.columns:
        financials["payment_amount_succeeded"] = 0

    if "payment_records_succeeded" not in financials.columns:
        financials["payment_records_succeeded"] = 0

    financials["successful_payment_difference"] = (
        financials["payment_amount_succeeded"]
        - financials["total_amount"]
    )

    financials["has_successful_payment"] = (
        financials["payment_records_succeeded"] > 0
    )

    financials["successful_payment_matches_order"] = (
        financials["successful_payment_difference"].abs() <= 0.01
    )

    print(
        "Orders with successful payments:",
        f"{financials['has_successful_payment'].sum():,}"
    )

    print(
        "Orders with exactly one successful payment:",
        f"{(financials['payment_records_succeeded'] == 1).sum():,}"
    )

    print(
        "Orders with multiple successful payments:",
        f"{(financials['payment_records_succeeded'] > 1).sum():,}"
    )

    print(
        "Orders without successful payments:",
        f"{(~financials['has_successful_payment']).sum():,}"
    )

    print(
        "Successful payment amounts matching order totals:",
        f"{financials['successful_payment_matches_order'].sum():,}"
    )

    print(
        "Successful payment amounts differing from order totals:",
        f"{(~financials['successful_payment_matches_order']).sum():,}"
    )

    print("\nSuccessful payment reconciliation by order status:")

    print(
        financials.groupby("order_status").agg(
            orders=("order_id", "count"),
            successful_payment_orders=(
                "has_successful_payment", "sum"
            ),
            successful_payment_records=(
                "payment_records_succeeded", "sum"
            ),
            successful_payment_amount=(
                "payment_amount_succeeded", "sum"
            ),
            order_total=("total_amount", "sum")
        ).to_string()
    )

    # ========================================================
    # 3. FAILED PAYMENT CHECKS
    # ========================================================

    print("\n3. FAILED PAYMENT SUMMARY")
    print("-" * 65)

    if "payment_records_failed" not in financials.columns:
        financials["payment_records_failed"] = 0

    if "payment_amount_failed" not in financials.columns:
        financials["payment_amount_failed"] = 0

    print(
        "Failed payment attempts:",
        f"{financials['payment_records_failed'].sum():,}"
    )

    print(
        "Orders with failed payment attempts:",
        f"{(financials['payment_records_failed'] > 0).sum():,}"
    )

    print(
        "Total failed payment amount:",
        f"{financials['payment_amount_failed'].sum():,.2f}"
    )

    # ========================================================
    # 4. REFUND AGGREGATION
    # ========================================================

    print("\n4. REFUND RECONCILIATION")
    print("-" * 65)

    refund_summary = (
        refunds.groupby(["order_id", "status"], as_index=False)
        .agg(
            tickets=("ticket_id", "count"),
            refund_amount=("refund_amount", "sum")
        )
    )

    print("\nRefund status totals:")
    print(
        refunds.groupby("status").agg(
            tickets=("ticket_id", "count"),
            unique_orders=("order_id", "nunique"),
            refund_amount=("refund_amount", "sum")
        ).to_string()
    )

    # ========================================================
    # 5. ORDER FINANCIAL CONTROL
    # ========================================================

    print("\n5. ORDER FINANCIAL CONTROL")
    print("-" * 65)

    expected_total = (
        financials["subtotal_amount"]
        + financials["delivery_fee"]
        - financials["discount_amount"]
    )

    financials["order_calculation_difference"] = (
        financials["total_amount"] - expected_total
    )

    print(
        "Orders where total_amount differs from "
        "subtotal + delivery fee - discount:",
        f"{(financials['order_calculation_difference'].abs() > 0.01).sum():,}"
    )

    # ========================================================
    # 6. SAVE RECONCILIATION DETAIL
    # ========================================================

    output_folder = GOLD_PATH / "Integrated_Analytics"
    output_folder.mkdir(parents=True, exist_ok=True)

    output_file = (
        output_folder
        / "order_financial_reconciliation.parquet"
    )

    financials.to_parquet(
        output_file,
        index=False
    )

    print(f"\nReconciliation detail saved: {output_file}")
    print("\nORDER FINANCIAL RECONCILIATION COMPLETED.")


if __name__ == "__main__":
    main()
