
from pathlib import Path
import pandas as pd
import re


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

BRONZE_PATH = (
    PROJECT_ROOT
    / "Data_Lake"
    / "Bronze"
    / "Google_Drive"
)

SILVER_PATH = (
    PROJECT_ROOT
    / "Data_Lake"
    / "Silver"
    / "Google_Drive"
)

SILVER_PATH.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# FIND EXCEL FILES
# --------------------------------------------------

excel_files = sorted(BRONZE_PATH.glob("*.xlsx"))

if not excel_files:
    raise FileNotFoundError(
        f"No Excel files found in {BRONZE_PATH}"
    )

print(f"Excel files found: {len(excel_files)}")


# --------------------------------------------------
# STANDARDISE COLUMN NAMES
# --------------------------------------------------

def standardise_column_name(column):
    column = str(column).strip().lower()
    column = re.sub(r"[^a-z0-9]+", "_", column)
    return column.strip("_")


# --------------------------------------------------
# PROCESS EACH WORKBOOK
# --------------------------------------------------

total_original_rows = 0
total_final_rows = 0
total_sheets = 0

for excel_file in excel_files:

    print("\n" + "=" * 60)
    print(f"WORKBOOK: {excel_file.name}")
    print("=" * 60)

    workbook_name = excel_file.stem

    sheets = pd.read_excel(
        excel_file,
        sheet_name=None,
        engine="openpyxl"
    )

    for sheet_name, df in sheets.items():

        total_sheets += 1

        original_rows = len(df)
        total_original_rows += original_rows

        print(f"\nWorksheet: {sheet_name}")
        print(f"Original records: {original_rows:,}")

        # Standardise column names
        df.columns = [
            standardise_column_name(column)
            for column in df.columns
        ]

        # Remove completely empty rows and columns
        df = df.dropna(how="all")
        df = df.dropna(axis=1, how="all")

        # Clean text values without changing business meaning
        for column in df.select_dtypes(
            include=["object", "string"]
        ).columns:

            df[column] = df[column].map(
                lambda value: value.strip()
                if isinstance(value, str)
                else value
            )

        # Remove exact duplicate rows only
        before_deduplication = len(df)

        df = df.drop_duplicates()

        duplicates_removed = (
            before_deduplication - len(df)
        )

        # Create a safe worksheet filename
        safe_sheet_name = re.sub(
            r"[^a-zA-Z0-9_-]+",
            "_",
            str(sheet_name).strip()
        ).strip("_").lower()

        if not safe_sheet_name:
            safe_sheet_name = "sheet"

        output_folder = SILVER_PATH / workbook_name
        output_folder.mkdir(parents=True, exist_ok=True)

        output_file = (
            output_folder
            / f"{safe_sheet_name}.parquet"
        )

        # Save cleaned worksheet
        df.to_parquet(
            output_file,
            index=False,
            engine="pyarrow"
        )

        total_final_rows += len(df)

        print(f"Columns: {len(df.columns)}")
        print(f"Exact duplicates removed: {duplicates_removed:,}")
        print(f"Final records: {len(df):,}")
        print(f"Saved: {output_file}")


# --------------------------------------------------
# TRANSFORMATION SUMMARY
# --------------------------------------------------

print("\n" + "=" * 60)
print("GOOGLE DRIVE SILVER TRANSFORMATION SUMMARY")
print("=" * 60)

print(f"Workbooks processed: {len(excel_files)}")
print(f"Worksheets processed: {total_sheets}")
print(f"Original records: {total_original_rows:,}")
print(f"Final records: {total_final_rows:,}")
print(
    f"Records removed: "
    f"{total_original_rows - total_final_rows:,}"
)

print(f"\nSilver location: {SILVER_PATH}")

print("\nGoogle Drive Silver transformation completed.")
