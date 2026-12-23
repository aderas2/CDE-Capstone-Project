
from pathlib import Path
import pandas as pd


# ============================================================
# PROJECT CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

SILVER_PATH = (
    PROJECT_ROOT / "Data_Lake" / "Silver" / "Google_Drive"
)

GOLD_PATH = (
    PROJECT_ROOT / "Data_Lake" / "Gold" / "Google_Drive"
)


def load_silver(workbook):
    """Load a Google Drive Silver worksheet."""
    source = SILVER_PATH / workbook / "sheet1.parquet"

    if not source.exists():
        raise FileNotFoundError(
            f"Silver file not found: {source}"
        )

    return pd.read_parquet(source)


def save_gold(df, folder, filename):
    """Save a Gold dataset."""
    output_folder = GOLD_PATH / folder
    output_folder.mkdir(parents=True, exist_ok=True)

    output_file = output_folder / filename

    df.to_parquet(
        output_file,
        index=False,
        engine="pyarrow"
    )

    return output_file


# ============================================================
# 1. FACT COURIER SHIFTS
# ============================================================

def build_fact_courier_shifts():

    print("\nBUILDING FACT_COURIER_SHIFTS")
    print("=" * 55)

    df = load_silver("courier_shifts_incentives")

    required = [
        "shift_id",
        "courier_id",
        "city",
        "vehicle_type",
        "shift_start_ts",
        "shift_end_ts",
        "base_hourly_rate",
        "peak_bonus_per_order"
    ]

    if not set(required).issubset(df.columns):
        raise ValueError("Missing required courier shift columns.")

    if df["shift_id"].isna().any():
        raise ValueError("Null shift IDs detected.")

    if df["shift_id"].duplicated().any():
        raise ValueError("Duplicate shift IDs detected.")

    df["city"] = df["city"].astype("string").str.strip().str.title()
    df["vehicle_type"] = (
        df["vehicle_type"].astype("string").str.strip().str.lower()
    )

    df["shift_start_ts"] = pd.to_datetime(
        df["shift_start_ts"], errors="coerce"
    )

    df["shift_end_ts"] = pd.to_datetime(
        df["shift_end_ts"], errors="coerce"
    )

    df["base_hourly_rate"] = pd.to_numeric(
        df["base_hourly_rate"], errors="coerce"
    )

    df["peak_bonus_per_order"] = pd.to_numeric(
        df["peak_bonus_per_order"], errors="coerce"
    )

    if df[
        ["shift_start_ts", "shift_end_ts", "base_hourly_rate"]
    ].isna().any().any():
        raise ValueError("Invalid shift timestamps or base rates.")

    df["shift_duration_hours"] = (
        df["shift_end_ts"] - df["shift_start_ts"]
    ).dt.total_seconds() / 3600

    if (df["shift_duration_hours"] <= 0).any():
        raise ValueError("Invalid shift duration detected.")

    if (df["base_hourly_rate"] < 0).any():
        raise ValueError("Negative base hourly rate detected.")

    df["estimated_base_shift_cost"] = (
        df["shift_duration_hours"] * df["base_hourly_rate"]
    )

    df["shift_date"] = df["shift_start_ts"].dt.date

    output_columns = required + [
        "shift_date",
        "shift_duration_hours",
        "estimated_base_shift_cost"
    ]

    gold = (
        df[output_columns]
        .sort_values(["shift_start_ts", "shift_id"])
        .reset_index(drop=True)
    )

    output = save_gold(
        gold,
        "Courier_Shifts_Incentives",
        "fact_courier_shifts.parquet"
    )

    print(f"Source records: {len(df):,}")
    print(f"Gold records: {len(gold):,}")
    print(f"Gold columns: {len(gold.columns)}")
    print(f"Unique shifts: {gold['shift_id'].nunique():,}")
    print(
        f"Total scheduled shift hours: "
        f"{gold['shift_duration_hours'].sum():,.2f}"
    )
    print(
        f"Estimated base shift cost: "
        f"{gold['estimated_base_shift_cost'].sum():,.2f}"
    )

    print("\nVehicle distribution:")
    print(gold["vehicle_type"].value_counts().to_string())

    print("\nCity distribution:")
    print(gold["city"].value_counts().to_string())

    print(f"\nGold output: {output}")

    return {
        "dataset": "fact_courier_shifts",
        "records": len(gold),
        "columns": len(gold.columns),
        "output": str(output)
    }


# ============================================================
# 2. DIM MARKETING CAMPAIGNS
# ============================================================

def build_dim_marketing_campaigns():

    print("\nBUILDING DIM_MARKETING_CAMPAIGNS")
    print("=" * 55)

    df = load_silver("marketing_campaigns_promos")

    required = [
        "campaign_promo_id",
        "campaign_name",
        "promo_code",
        "discount_type",
        "discount_value",
        "min_order_subtotal",
        "start_date",
        "end_date",
        "target_city"
    ]

    if not set(required).issubset(df.columns):
        raise ValueError("Missing required marketing campaign columns.")

    if df["campaign_promo_id"].isna().any():
        raise ValueError("Null campaign IDs detected.")

    if df["campaign_promo_id"].duplicated().any():
        raise ValueError("Duplicate campaign IDs detected.")

    for column in [
        "campaign_name",
        "promo_code",
        "discount_type",
        "target_city"
    ]:
        df[column] = (
            df[column].astype("string").str.strip()
        )

    df["promo_code"] = df["promo_code"].str.upper()
    df["discount_type"] = df["discount_type"].str.lower()
    df["target_city"] = df["target_city"].str.upper()

    for column in ["discount_value", "min_order_subtotal"]:
        df[column] = pd.to_numeric(
            df[column], errors="coerce"
        )

    for column in ["start_date", "end_date"]:
        df[column] = pd.to_datetime(
            df[column], errors="coerce"
        )

    if df[
        ["discount_value", "min_order_subtotal",
         "start_date", "end_date"]
    ].isna().any().any():
        raise ValueError("Invalid marketing campaign values detected.")

    if not df["discount_type"].isin(
        ["percentage", "fixed_amount"]
    ).all():
        raise ValueError("Unexpected discount type detected.")

    if (df["discount_value"] < 0).any():
        raise ValueError("Negative discount value detected.")

    if (
        (df["discount_type"] == "percentage")
        & (df["discount_value"] > 100)
    ).any():
        raise ValueError("Percentage discount exceeds 100.")

    if (df["min_order_subtotal"] < 0).any():
        raise ValueError("Negative minimum order subtotal detected.")

    if (df["end_date"] < df["start_date"]).any():
        raise ValueError("Invalid campaign date range detected.")

    gold = (
        df[required]
        .sort_values("campaign_promo_id")
        .reset_index(drop=True)
    )

    output = save_gold(
        gold,
        "Marketing_Campaigns_Promos",
        "dim_marketing_campaigns.parquet"
    )

    print(f"Source records: {len(df):,}")
    print(f"Gold records: {len(gold):,}")
    print(f"Gold columns: {len(gold.columns)}")
    print(
        f"Unique campaigns: "
        f"{gold['campaign_promo_id'].nunique():,}"
    )

    print("\nDiscount type distribution:")
    print(gold["discount_type"].value_counts().to_string())

    print("\nCampaign target distribution:")
    print(gold["target_city"].value_counts().to_string())

    print(f"\nGold output: {output}")

    return {
        "dataset": "dim_marketing_campaigns",
        "records": len(gold),
        "columns": len(gold.columns),
        "output": str(output)
    }


# ============================================================
# 3. FACT RESTAURANT COMMISSION CONTRACTS
# ============================================================

def build_fact_restaurant_commission_contracts():

    print("\nBUILDING FACT_RESTAURANT_COMMISSION_CONTRACTS")
    print("=" * 55)

    df = load_silver("restuarant_commission_contracts")

    required = [
        "contract_id",
        "restaurant_id",
        "restaurant_name",
        "commission_pct",
        "onboarding_fee",
        "effective_from",
        "effective_to"
    ]

    if not set(required).issubset(df.columns):
        raise ValueError("Missing required commission contract columns.")

    if df["contract_id"].isna().any():
        raise ValueError("Null contract IDs detected.")

    if df["contract_id"].duplicated().any():
        raise ValueError("Duplicate contract IDs detected.")

    df["restaurant_name"] = (
        df["restaurant_name"].astype("string").str.strip()
    )

    df["commission_pct"] = pd.to_numeric(
        df["commission_pct"], errors="coerce"
    )

    df["onboarding_fee"] = pd.to_numeric(
        df["onboarding_fee"], errors="coerce"
    )

    for column in ["effective_from", "effective_to"]:
        df[column] = pd.to_datetime(
            df[column], errors="coerce"
        )

    if df[
        ["commission_pct", "onboarding_fee",
         "effective_from", "effective_to"]
    ].isna().any().any():
        raise ValueError("Invalid commission contract values detected.")

    if (
        (df["commission_pct"] < 0)
        | (df["commission_pct"] > 100)
    ).any():
        raise ValueError("Commission percentage must be between 0 and 100.")

    if (df["onboarding_fee"] < 0).any():
        raise ValueError("Negative onboarding fee detected.")

    if (df["effective_to"] < df["effective_from"]).any():
        raise ValueError("Invalid contract effective date range.")

    # Retain every contract.
    # A restaurant can have multiple effective-dated contracts.

    gold = (
        df[required]
        .sort_values(["restaurant_id", "effective_from", "contract_id"])
        .reset_index(drop=True)
    )

    gold["contract_duration_days"] = (
        gold["effective_to"] - gold["effective_from"]
    ).dt.days + 1

    output = save_gold(
        gold,
        "Restaurant_Commission_Contracts",
        "fact_restaurant_commission_contracts.parquet"
    )

    print(f"Source records: {len(df):,}")
    print(f"Gold records: {len(gold):,}")
    print(f"Gold columns: {len(gold.columns)}")
    print(f"Unique contracts: {gold['contract_id'].nunique():,}")
    print(
        f"Unique restaurants: "
        f"{gold['restaurant_id'].nunique():,}"
    )

    print("\nCommission percentage distribution:")
    print(
        gold["commission_pct"]
        .value_counts()
        .sort_index()
        .to_string()
    )

    print(f"\nGold output: {output}")

    return {
        "dataset": "fact_restaurant_commission_contracts",
        "records": len(gold),
        "columns": len(gold.columns),
        "output": str(output)
    }


# ============================================================
# 4. FACT SUPPORT REFUNDS AND DISPUTES
# ============================================================

def build_fact_support_refunds_disputes():

    print("\nBUILDING FACT_SUPPORT_REFUNDS_DISPUTES")
    print("=" * 55)

    df = load_silver("support_refunds_disputes")

    required = [
        "ticket_id",
        "order_id",
        "reason",
        "refund_amount",
        "status",
        "created_at"
    ]

    if not set(required).issubset(df.columns):
        raise ValueError("Missing required support/refund columns.")

    if df["ticket_id"].isna().any():
        raise ValueError("Null support ticket IDs detected.")

    if df["ticket_id"].duplicated().any():
        raise ValueError("Duplicate support ticket IDs detected.")

    # Preserve the original order ID for audit and lineage.
    df["order_id_source"] = df["order_id"]

    # Normalise order IDs for later joining to Superbase Gold.
    df["order_id"] = (
        df["order_id"]
        .astype("string")
        .str.strip()
        .str.replace(r"^#+", "", regex=True)
        .str.lower()
    )

    df["reason"] = (
        df["reason"].astype("string").str.strip().str.lower()
    )

    df["status"] = (
        df["status"].astype("string").str.strip().str.lower()
    )

    df["refund_amount"] = pd.to_numeric(
        df["refund_amount"], errors="coerce"
    )

    df["created_at"] = pd.to_datetime(
        df["created_at"], errors="coerce"
    )

    if df[
        ["refund_amount", "created_at"]
    ].isna().any().any():
        raise ValueError("Invalid refund amount or ticket date detected.")

    if (df["refund_amount"] < 0).any():
        raise ValueError("Negative refund amounts detected.")

    output_columns = [
        "ticket_id",
        "order_id",
        "order_id_source",
        "reason",
        "refund_amount",
        "status",
        "created_at"
    ]

    gold = (
        df[output_columns]
        .sort_values(["created_at", "ticket_id"])
        .reset_index(drop=True)
    )

    output = save_gold(
        gold,
        "Support_Refunds_Disputes",
        "fact_support_refunds_disputes.parquet"
    )

    print(f"Source records: {len(df):,}")
    print(f"Gold records: {len(gold):,}")
    print(f"Gold columns: {len(gold.columns)}")
    print(f"Unique tickets: {gold['ticket_id'].nunique():,}")
    print(
        f"Total refund value: "
        f"{gold['refund_amount'].sum():,.2f}"
    )

    print("\nSupport reason distribution:")
    print(gold["reason"].value_counts().to_string())

    print("\nTicket status distribution:")
    print(gold["status"].value_counts().to_string())

    print(f"\nGold output: {output}")

    return {
        "dataset": "fact_support_refunds_disputes",
        "records": len(gold),
        "columns": len(gold.columns),
        "output": str(output)
    }


# ============================================================
# MASTER EXECUTION
# ============================================================

def main():

    print("\n")
    print("#" * 65)
    print("CDEBITE - GOOGLE DRIVE GOLD TRANSFORMATIONS")
    print("#" * 65)

    transformations = [
        build_fact_courier_shifts,
        build_dim_marketing_campaigns,
        build_fact_restaurant_commission_contracts,
        build_fact_support_refunds_disputes
    ]

    results = []
    failures = []

    for transformation in transformations:

        try:
            result = transformation()
            results.append(result)

            print("\nTransformation completed successfully.")

        except Exception as error:
            failures.append({
                "transformation": transformation.__name__,
                "error": str(error)
            })

            print(
                f"\nERROR in {transformation.__name__}: {error}"
            )

    # --------------------------------------------------------
    # OVERALL SUMMARY
    # --------------------------------------------------------

    print("\n")
    print("#" * 65)
    print("GOOGLE DRIVE GOLD TRANSFORMATION SUMMARY")
    print("#" * 65)

    print(f"Successful transformations: {len(results)}")
    print(f"Failed transformations: {len(failures)}")

    if results:

        summary = pd.DataFrame(results)

        print("\nSUCCESSFUL DATASETS:")
        print(
            summary[
                ["dataset", "records", "columns"]
            ].to_string(index=False)
        )

        print(
            f"\nTotal Gold records created: "
            f"{summary['records'].sum():,}"
        )

    if failures:

        print("\nFAILED DATASETS:")

        for failure in failures:
            print(f"\n{failure['transformation']}")
            print(f"Reason: {failure['error']}")

    if failures:
        raise RuntimeError(
            "One or more Google Drive Gold transformations failed. "
            "Review the errors above."
        )

    print("\nAll Google Drive Gold transformations completed successfully.")


if __name__ == "__main__":
    main()
