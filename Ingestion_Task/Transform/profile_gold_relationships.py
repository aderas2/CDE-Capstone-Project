
from pathlib import Path
import pandas as pd


# ============================================================
# CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]
GOLD_PATH = PROJECT_ROOT / "Data_Lake" / "Gold"

SUPERBASE = GOLD_PATH / "Superbase"
S3_EVENTS = GOLD_PATH / "S3" / "App_Events"
S3_GPS = GOLD_PATH / "S3" / "Driver_GPS_Pings"
GOOGLE = GOLD_PATH / "Google_Drive"

OUTPUT_FILE = GOLD_PATH / "integrated_relationship_profile.csv"


# ============================================================
# LOAD DATASETS
# ============================================================

def load_dataset(folder, filename):
    path = folder / filename

    if not path.exists():
        raise FileNotFoundError(f"Dataset not found: {path}")

    return pd.read_parquet(path)


def main():

    print("\nCDEBITE GOLD RELATIONSHIP PROFILING")
    print("=" * 65)

    orders = load_dataset(SUPERBASE, "fact_orders.parquet")
    order_items = load_dataset(SUPERBASE, "fact_order_items.parquet")
    payments = load_dataset(SUPERBASE, "fact_payments.parquet")

    restaurants = load_dataset(SUPERBASE, "dim_restaurants.parquet")
    users = load_dataset(SUPERBASE, "dim_users.parquet")
    couriers = load_dataset(SUPERBASE, "dim_couriers.parquet")

    contracts = load_dataset(
        GOOGLE / "Restaurant_Commission_Contracts",
        "fact_restaurant_commission_contracts.parquet"
    )

    campaigns = load_dataset(
        GOOGLE / "Marketing_Campaigns_Promos",
        "dim_marketing_campaigns.parquet"
    )

    refunds = load_dataset(
        GOOGLE / "Support_Refunds_Disputes",
        "fact_support_refunds_disputes.parquet"
    )

    app_events = load_dataset(
        S3_EVENTS, "fact_app_events.parquet"
    )

    gps = load_dataset(
        S3_GPS, "fact_driver_gps_pings.parquet"
    )

    results = []

    def report(name, metric, value, observation=""):
        results.append({
            "relationship": name,
            "metric": metric,
            "value": value,
            "observation": observation
        })

        print(f"{metric}: {value}")
        if observation:
            print(f"  {observation}")

    # ========================================================
    # 1. ORDER RELATIONSHIPS
    # ========================================================

    print("\n1. ORDER RELATIONSHIPS")
    print("-" * 65)

    order_ids = set(orders["order_id"].dropna())

    report(
        "Orders",
        "Total orders",
        f"{len(orders):,}"
    )

    report(
        "Orders",
        "Unique order IDs",
        f"{orders['order_id'].nunique():,}"
    )

    report(
        "Orders to users",
        "Orders with unmatched user IDs",
        f"{(~orders['user_id'].isin(users['user_id'])).sum():,}"
    )

    report(
        "Orders to restaurants",
        "Orders with unmatched restaurant IDs",
        f"{(~orders['restaurant_id'].isin(restaurants['restaurant_id'])).sum():,}"
    )

    report(
        "Orders to couriers",
        "Orders with unmatched non-null courier IDs",
        f"{(~orders.loc[orders['courier_id'].notna(), 'courier_id'].isin(couriers['courier_id'])).sum():,}"
    )

    # ========================================================
    # 2. ORDER ITEMS
    # ========================================================

    print("\n2. ORDER ITEM RELATIONSHIPS")
    print("-" * 65)

    item_counts = order_items.groupby("order_id").size()

    item_totals = (
        order_items.groupby("order_id")["line_total"]
        .sum()
        .rename("item_total")
    )

    item_check = orders[
        ["order_id", "subtotal_amount"]
    ].merge(
        item_totals,
        on="order_id",
        how="left"
    )

    item_check["item_total"] = item_check["item_total"].fillna(0)

    item_check["difference"] = (
        item_check["subtotal_amount"] - item_check["item_total"]
    )

    report(
        "Orders to order items",
        "Orders without order items",
        f"{(~orders['order_id'].isin(item_counts.index)).sum():,}"
    )

    report(
        "Orders to order items",
        "Orders with multiple item records",
        f"{(item_counts > 1).sum():,}"
    )

    report(
        "Order item financial check",
        "Orders where item total differs from subtotal by more than 0.01",
        f"{(item_check['difference'].abs() > 0.01).sum():,}"
    )

    # ========================================================
    # 3. PAYMENTS
    # ========================================================

    print("\n3. PAYMENT RELATIONSHIPS")
    print("-" * 65)

    payment_counts = payments.groupby("order_id").size()

    report(
        "Orders to payments",
        "Orders without payment records",
        f"{(~orders['order_id'].isin(payment_counts.index)).sum():,}"
    )

    report(
        "Orders to payments",
        "Orders with multiple payment attempts",
        f"{(payment_counts > 1).sum():,}"
    )

    report(
        "Payments",
        "Payment records with unmatched orders",
        f"{(~payments['order_id'].isin(order_ids)).sum():,}"
    )

    print("\nPayment status distribution:")
    print(payments["payment_status"].value_counts(dropna=False).to_string())

    print("\nPayment method distribution:")
    print(payments["payment_method"].value_counts(dropna=False).to_string())

    # ========================================================
    # 4. RESTAURANT COMMISSION CONTRACTS
    # ========================================================

    print("\n4. RESTAURANT COMMISSION CONTRACTS")
    print("-" * 65)

    contract_restaurants = set(contracts["restaurant_id"].dropna())

    report(
        "Contracts",
        "Unique restaurants with contracts",
        f"{len(contract_restaurants):,}"
    )

    report(
        "Contracts",
        "Restaurants with multiple contracts",
        f"{(contracts.groupby('restaurant_id').size() > 1).sum():,}"
    )

    # Compare order dates against effective contract dates.
    order_contracts = orders[
        ["order_id", "restaurant_id", "order_date"]
    ].merge(
        contracts[
            ["restaurant_id", "contract_id",
             "effective_from", "effective_to"]
        ],
        on="restaurant_id",
        how="left"
    )

    order_contracts["order_date"] = pd.to_datetime(
        order_contracts["order_date"], errors="coerce"
    ).dt.date

    order_contracts["effective_from"] = pd.to_datetime(
        order_contracts["effective_from"], errors="coerce"
    ).dt.date

    order_contracts["effective_to"] = pd.to_datetime(
        order_contracts["effective_to"], errors="coerce"
    ).dt.date

    valid_contracts = order_contracts[
        (order_contracts["order_date"] >= order_contracts["effective_from"])
        & (order_contracts["order_date"] <= order_contracts["effective_to"])
    ]

    contract_matches = (
        valid_contracts.groupby("order_id")["contract_id"]
        .nunique()
    )

    report(
        "Order contract matching",
        "Orders with no effective contract",
        f"{len(orders) - len(contract_matches):,}"
    )

    report(
        "Order contract matching",
        "Orders with exactly one effective contract",
        f"{(contract_matches == 1).sum():,}"
    )

    report(
        "Order contract matching",
        "Orders with multiple effective contracts",
        f"{(contract_matches > 1).sum():,}"
    )

    # ========================================================
    # 5. MARKETING CAMPAIGNS
    # ========================================================

    print("\n5. MARKETING CAMPAIGN RELATIONSHIPS")
    print("-" * 65)

    orders_with_promo = orders[
        orders["promo_code"].notna()
    ].copy()

    orders_with_promo["promo_code"] = (
        orders_with_promo["promo_code"]
        .astype("string").str.strip().str.upper()
    )

    campaign_codes = set(
        campaigns["promo_code"].dropna().astype(str).str.upper()
    )

    matched_promos = orders_with_promo[
        orders_with_promo["promo_code"].isin(campaign_codes)
    ]

    report(
        "Orders to campaigns",
        "Orders with a promo code",
        f"{len(orders_with_promo):,}"
    )

    report(
        "Orders to campaigns",
        "Orders with a matching campaign code",
        f"{len(matched_promos):,}"
    )

    report(
        "Orders to campaigns",
        "Orders with unmatched promo codes",
        f"{len(orders_with_promo) - len(matched_promos):,}"
    )

    # ========================================================
    # 6. SUPPORT REFUNDS AND DISPUTES
    # ========================================================

    print("\n6. SUPPORT AND REFUND RELATIONSHIPS")
    print("-" * 65)

    report(
        "Refunds to orders",
        "Tickets with unmatched order IDs",
        f"{(~refunds['order_id'].isin(order_ids)).sum():,}"
    )

    report(
        "Refunds to orders",
        "Unique orders with support tickets",
        f"{refunds['order_id'].nunique():,}"
    )

    report(
        "Refunds",
        "Total refund amount",
        f"{refunds['refund_amount'].sum():,.2f}"
    )

    print("\nRefund ticket status distribution:")
    print(refunds["status"].value_counts(dropna=False).to_string())

    # ========================================================
    # 7. APP EVENTS
    # ========================================================

    print("\n7. APP EVENT RELATIONSHIPS")
    print("-" * 65)

    event_orders = app_events[
        app_events["order_id"].notna()
    ]

    report(
        "App events to orders",
        "Events containing an order ID",
        f"{len(event_orders):,}"
    )

    report(
        "App events to orders",
        "Events with unmatched order IDs",
        f"{(~event_orders['order_id'].isin(order_ids)).sum():,}"
    )

    print("\nEvent type distribution:")
    print(app_events["event_name"].value_counts().to_string())

    # ========================================================
    # 8. GPS PINGS
    # ========================================================

    print("\n8. GPS RELATIONSHIPS")
    print("-" * 65)

    gps_orders = gps[gps["order_id"].notna()]

    report(
        "GPS to couriers",
        "Pings with unmatched courier IDs",
        f"{(~gps['courier_id'].isin(couriers['courier_id'])).sum():,}"
    )

    report(
        "GPS to orders",
        "GPS pings containing an order ID",
        f"{len(gps_orders):,}"
    )

    report(
        "GPS to orders",
        "GPS pings with unmatched order IDs",
        f"{(~gps_orders['order_id'].isin(order_ids)).sum():,}"
    )

    report(
        "GPS",
        "Unique couriers represented",
        f"{gps['courier_id'].nunique():,}"
    )

    # ========================================================
    # 9. SAVE PROFILE REPORT
    # ========================================================

    print("\n9. SAVING RELATIONSHIP PROFILE")
    print("-" * 65)

    report_df = pd.DataFrame(results)

    report_df.to_csv(
        OUTPUT_FILE,
        index=False
    )

    print(f"\nProfile metrics generated: {len(report_df)}")
    print(f"Report saved to: {OUTPUT_FILE}")

    print("\nGOLD RELATIONSHIP PROFILING COMPLETED.")


if __name__ == "__main__":
    main()
