
from pathlib import Path
import pandas as pd

# ============================================================
# CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

GOLD_PATH = PROJECT_ROOT / "Data_Lake" / "Gold"

REPORT_PATH = (
    PROJECT_ROOT
    / "Data_Lake"
    / "Gold"
    / "gold_schema_inventory.csv"
)


# ============================================================
# INSPECT GOLD DATASETS
# ============================================================

def main():

    print("\nCDEBITE GOLD LAYER INSPECTION")
    print("=" * 65)

    parquet_files = sorted(GOLD_PATH.rglob("*.parquet"))

    if not parquet_files:
        raise FileNotFoundError(
            f"No Parquet files found under {GOLD_PATH}"
        )

    inventory = []

    print(f"\nGold datasets discovered: {len(parquet_files)}")

    for file in parquet_files:

        print("\n" + "=" * 65)
        print(f"DATASET: {file.stem}")
        print("-" * 65)

        df = pd.read_parquet(file)

        print(f"Records: {len(df):,}")
        print(f"Columns: {len(df.columns)}")

        print("\nCOLUMN SCHEMA:")
        for column in df.columns:
            print(
                f"{column:<35} "
                f"{str(df[column].dtype):<20} "
                f"Nulls: {df[column].isna().sum():,}"
            )

        print("\nDUPLICATE ROWS:")
        print(f"{df.duplicated().sum():,}")

        print("\nSAMPLE RECORD:")
        print(df.head(2).to_string(index=False))

        inventory.append({
            "dataset": file.stem,
            "source_group": str(
                file.parent.relative_to(GOLD_PATH)
            ),
            "records": len(df),
            "columns": len(df.columns),
            "column_names": ", ".join(df.columns),
            "duplicate_rows": int(df.duplicated().sum()),
            "file_path": str(
                file.relative_to(PROJECT_ROOT)
            )
        })

    # ========================================================
    # SAVE INVENTORY
    # ========================================================

    inventory_df = pd.DataFrame(inventory)

    inventory_df.to_csv(
        REPORT_PATH,
        index=False
    )

    print("\n")
    print("=" * 65)
    print("GOLD LAYER INVENTORY SUMMARY")
    print("=" * 65)

    print(
        inventory_df[
            ["dataset", "source_group", "records", "columns"]
        ].to_string(index=False)
    )

    print(f"\nTotal Gold datasets: {len(inventory_df)}")
    print(
        f"Total Gold records: "
        f"{inventory_df['records'].sum():,}"
    )

    print(f"\nInventory report: {REPORT_PATH}")
    print("\nGold layer inspection completed successfully.")


if __name__ == "__main__":
    main()
