
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]

SILVER_PATH = (
    PROJECT_ROOT / "Data_Lake" / "Silver" / "Google_Drive"
)

print("GOOGLE DRIVE SILVER DATA INSPECTION")
print("=" * 60)

for workbook_folder in sorted(SILVER_PATH.iterdir()):

    if not workbook_folder.is_dir():
        continue

    print(f"\nWORKBOOK: {workbook_folder.name}")
    print("-" * 60)

    for file in sorted(workbook_folder.glob("*.parquet")):

        df = pd.read_parquet(file)

        print(f"\nWorksheet: {file.stem}")
        print(f"Records: {len(df):,}")
        print(f"Columns: {len(df.columns)}")

        print("\nColumn names and data types:")

        for column, dtype in df.dtypes.items():
            print(f"{column}: {dtype}")

        print("\nSample records:")
        print(df.head(3).to_string(index=False))

print("\nGOOGLE DRIVE SILVER INSPECTION COMPLETED.")
