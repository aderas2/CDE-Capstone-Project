
from pathlib import Path
import pandas as pd


# ============================================================
# CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

GOLD = PROJECT_ROOT / "Data_Lake" / "Gold"

SUPERBASE = GOLD / "Superbase"
GOOGLE = GOLD / "Google_Drive"
OUTPUT_FOLDER = GOLD / "Integrated_Analytics"

OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_FOLDER / "fact_order_financials.parquet"


# ============================================================
# LOAD DATASETS
# ============================================================

def load_parquet(path):
    if not path.exists():
        raise FileNotFoundError(f"Dataset not found: {path}")

    return pd.read_parquet(path)


def main():

    print("\nBUILDING GOLD FACT_ORDER_FINANCIALS")
    print("=" * 65)

    orders = load_parquet(
        SUPERBASE / "fact_orders.parquet"
    )

    payments = load_parquet(
        SUPERBASE / "fact_payments.parquet"
    )

    contracts = load_parquet(
        GOOGLE / "Restaurant_Commission_Contracts"
        / "fact_restaurant_commission_contracts.parquet"
    )

    campaigns = load_parquet(
        GOOGLE / "Marketing_Campaigns_Promos"
        / "dim_marketing_campaigns.parquet"
    )

    refunds = load_parquet(
        GOOGLE / "Support_Refunds_Disputes"
        / "fact_support_refunds_disputes.parquet"
    )

    print(f"Orders loaded: {len(orders):,}")
    print(f"Payment records loaded: {len(payments):,}")
    print(f"Contracts loaded: {len(contracts):,}")
    print(f"Campaigns loaded: {len(campaigns):,}")
    print(f"Support tickets loaded: {len(refunds):,}")

    # ========================================================
    # 1. VALIDATE ORDER GRAIN
    # ========================================================

    if orders["order_id"].isna().any():
        raise ValueError("Null order IDs detected.")

    if orders["order_id"].duplicated().any():
        raise ValueError("Duplicate order IDs detected.")

    gold = orders.copy()

    # ========================================================
    # 2. AGGREGATE PAYMENT ATTEMPTS
    # ========================================================

    print("\nAGGREGATING PAYMENT ATTEMPTS")

    payment_summary = (
        payments.groupby(
            ["order_id", "payment_status"]
        )
        .agg(
            payment_records=("payment_id", "count"),
            payment_amount=("amount", "sum")
        )
        .unstack(fill_value=0)
    )

    payment_summary.columns = [
        f"{metric}_{status}"
        for metric, status in payment_summary.columns
    ]

    payment_summary = payment_summary.reset_index()

    gold = gold.merge(
        payment_summary,
        on="order_id",
        how="left",
        validate="one_to_one"
    )

    payment_columns = [
        col for col in gold.columns
        if col.startswith(("payment_records_", "payment_amount_"))
    ]

    gold[payment_columns] = gold[payment_columns].fillna(0)

    # Explicit payment measures
    gold["successful_payment_amount"] = (
        gold.get("payment_amount_succeeded", 0)
    )

    gold["failed_payment_amount"] = (
        gold.get("payment_amount_failed", 0)
    )

    gold["successful_payment_records"] = (
        gold.get("payment_records_succeeded", 0)
    )

    gold["failed_payment_records"] = (
        gold.get("payment_records_failed", 0)
    )

    gold["has_successful_payment"] = (
        gold["successful_payment_records"] > 0
    )

    gold["payment_reconciliation_difference"] = (
        gold["successful_payment_amount"] - gold["total_amount"]
    )

    # ========================================================
    # 3. MATCH EFFECTIVE RESTAURANT CONTRACT
    # ========================================================

    print("\nMATCHING RESTAURANT COMMISSION CONTRACTS")

    order_contracts = gold[
        ["order_id", "restaurant_id", "order_date"]
    ].copy()

    order_contracts["order_date"] = pd.to_datetime(
        order_contracts["order_date"],
        errors="coerce"
    ).dt.date

    contract_lookup = contracts[
        [
            "contract_id",
            "restaurant_id",
            "commission_pct",
            "onboarding_fee",
            "effective_from",
            "effective_to"
        ]
    ].copy()

    contract_lookup["effective_from"] = pd.to_datetime(
        contract_lookup["effective_from"],
        errors="coerce"
    ).dt.date

    contract_lookup["effective_to"] = pd.to_datetime(
        contract_lookup["effective_to"],
        errors="coerce"
    ).dt.date

    candidates = order_contracts.merge(
        contract_lookup,
        on="restaurant_id",
        how="left"
    )

    valid_contracts = candidates[
        (candidates["order_date"] >= candidates["effective_from"])
        & (candidates["order_date"] <= candidates["effective_to"])
    ].copy()

    contract_counts = (
        valid_contracts.groupby("order_id")["contract_id"]
        .nunique()
    )

    if len(contract_counts) != len(gold):
        raise ValueError(
            "Some orders do not have an effective commission contract."
        )

    if (contract_counts != 1).any():
        raise ValueError(
            "Orders with zero or multiple effective commission contracts."
        )

    valid_contracts = valid_contracts[
        [
            "order_id",
            "contract_id",
            "commission_pct",
            "onboarding_fee"
        ]
    ]

    gold = gold.merge(
        valid_contracts,
        on="order_id",
        how="left",
        validate="one_to_one"
    )

    gold["estimated_restaurant_commission"] = (
        gold["subtotal_amount"]
        * gold["commission_pct"]
        / 100
    )

    # ========================================================
    # 4. MATCH MARKETING CAMPAIGNS
    # ========================================================

    print("\nMATCHING MARKETING CAMPAIGNS")

    gold["promo_code"] = (
        gold["promo_code"]
        .astype("string")
        .str.strip()
        .str.upper()
    )

    campaigns["promo_code"] = (
        campaigns["promo_code"]
        .astype("string")
        .str.strip()
        .str.upper()
    )

    if campaigns["promo_code"].duplicated().any():
        raise ValueError(
            "Duplicate campaign promo codes detected. "
            "Resolve campaign mapping before joining."
        )

    campaign_lookup = campaigns[
        [
            "campaign_promo_id",
            "campaign_name",
            "promo_code",
            "discount_type",
            "discount_value",
            "target_city"
        ]
    ]

    gold = gold.merge(
        campaign_lookup,
        on="promo_code",
        how="left",
        validate="many_to_one"
    )

    # ========================================================
    # 5. AGGREGATE SUPPORT REFUNDS
    # ========================================================

    print("\nAGGREGATING SUPPORT REFUNDS")

    refund_summary = (
        refunds.groupby(["order_id", "status"])
        .agg(
            ticket_count=("ticket_id", "count"),
            refund_amount=("refund_amount", "sum")
        )
        .unstack(fill_value=0)
    )

    refund_summary.columns = [
        f"{metric}_{status}"
        for metric, status in refund_summary.columns
    ]

    refund_summary = refund_summary.reset_index()

    gold = gold.merge(
        refund_summary,
        on="order_id",
        how="left",
        validate="one_to_one"
    )

    refund_columns = [
        col for col in gold.columns
        if col.startswith(("ticket_count_", "refund_amount_"))
    ]

    gold[refund_columns] = gold[refund_columns].fillna(0)

    gold["approved_refund_amount"] = (
        gold.get("refund_amount_approved", 0)
    )

    gold["pending_refund_amount"] = (
        gold.get("refund_amount_pending", 0)
    )

    gold["total_support_tickets"] = (
        gold.get("ticket_count_approved", 0)
        + gold.get("ticket_count_pending", 0)
    )

    # ========================================================
    # 6. CALCULATE FINANCIAL MEASURES
    # ========================================================

    print("\nCALCULATING FINANCIAL MEASURES")

    gold["net_collected_after_approved_refunds"] = (
        gold["successful_payment_amount"]
        - gold["approved_refund_amount"]
    )

    gold["order_value_reconciliation_difference"] = (
        gold["total_amount"]
        - (
            gold["subtotal_amount"]
            + gold["delivery_fee"]
            - gold["discount_amount"]
        )
    )

    # ========================================================
    # 7. VALIDATE FINAL GRAIN
    # ========================================================

    if len(gold) != len(orders):
        raise ValueError(
            "Integrated Gold record count differs from order count."
        )

    if gold["order_id"].duplicated().any():
        raise ValueError(
            "Duplicate order IDs detected in integrated Gold."
        )

    if gold["contract_id"].isna().any():
        raise ValueError(
            "Missing contract assignment detected."
        )

    # ========================================================
    # 8. SAVE GOLD DATASET
    # ========================================================

    gold = gold.sort_values("placed_at").reset_index(drop=True)

    gold.to_parquet(
        OUTPUT_FILE,
        index=False,
        engine="pyarrow"
    )

    # ========================================================
    # 9. SUMMARY
    # ========================================================

    print("\nFACT_ORDER_FINANCIALS SUMMARY")
    print("-" * 65)

    print(f"Source orders: {len(orders):,}")
    print(f"Gold records: {len(gold):,}")
    print(f"Gold columns: {len(gold.columns)}")
    print(f"Unique orders: {gold['order_id'].nunique():,}")

    print(
        "\nSuccessful payment amount: "
        f"{gold['successful_payment_amount'].sum():,.2f} EUR"
    )

    print(
        "Failed payment attempt amount: "
        f"{gold['failed_payment_amount'].sum():,.2f} EUR"
    )

    print(
        "Estimated restaurant commission: "
        f"{gold['estimated_restaurant_commission'].sum():,.2f} EUR"
    )

    print(
        "Approved refunds: "
        f"{gold['approved_refund_amount'].sum():,.2f} EUR"
    )

    print(
        "Pending refunds: "
        f"{gold['pending_refund_amount'].sum():,.2f} EUR"
    )

    print(
        "Net collected after approved refunds: "
        f"{gold['net_collected_after_approved_refunds'].sum():,.2f} EUR"
    )

    print(
        "\nOrders with successful payments: "
        f"{gold['has_successful_payment'].sum():,}"
    )

    print(
        "Orders with support tickets: "
        f"{(gold['total_support_tickets'] > 0).sum():,}"
    )

    print(
        "Orders with campaign matches: "
        f"{gold['campaign_promo_id'].notna().sum():,}"
    )

    print(f"\nGold output: {OUTPUT_FILE}")
    print("\nFACT_ORDER_FINANCIALS completed successfully.")


if __name__ == "__main__":
    main()
