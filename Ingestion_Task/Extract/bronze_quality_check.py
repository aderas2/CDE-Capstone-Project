
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BRONZE_PATH = PROJECT_ROOT / "Data_Lake" / "Bronze"

results = []

def record_result(source, file_path, status, details):
    results.append({
        "source": source,
        "file": file_path.name,
        "status": status,
        "details": details
    })

# PostgreSQL Parquet validation
postgres_path = BRONZE_PATH / "PostgreSQL"

for file_path in postgres_path.rglob("*.parquet"):
    try:
        df = pd.read_parquet(file_path)
        status = "PASS" if not df.empty else "WARNING"
        details = f"{len(df):,} rows, {len(df.columns)} columns"
        record_result("PostgreSQL", file_path, status, details)
    except Exception as exc:
        record_result("PostgreSQL", file_path, "FAIL", str(exc))

# S3 Parquet validation
s3_path = BRONZE_PATH / "S3"

for file_path in s3_path.rglob("*.parquet"):
    try:
        df = pd.read_parquet(file_path)
        status = "PASS" if not df.empty else "WARNING"
        details = f"{len(df):,} rows, {len(df.columns)} columns"
        record_result("S3", file_path, status, details)
    except Exception as exc:
        record_result("S3", file_path, "FAIL", str(exc))

# Google Drive Excel validation
google_path = BRONZE_PATH / "Google_Drive"

for file_path in google_path.glob("*.xlsx"):
    try:
        excel_file = pd.ExcelFile(file_path)
        status = "PASS" if excel_file.sheet_names else "WARNING"
        details = f"{len(excel_file.sheet_names)} sheets"
        record_result("Google_Drive", file_path, status, details)
    except Exception as exc:
        record_result("Google_Drive", file_path, "FAIL", str(exc))

# Display results
report = pd.DataFrame(results)

print("\nBRONZE DATA QUALITY REPORT")
print("=" * 70)

if report.empty:
    print("No source files found. Check your Bronze directory.")
else:
    print(report.to_string(index=False))

    print("\nSUMMARY")
    print(report.groupby(["source", "status"]).size().to_string())

    output_path = BRONZE_PATH / "bronze_quality_report.csv"
    report.to_csv(output_path, index=False)
    print(f"\nReport saved to: {output_path}")

    print(f"\nTotal files checked: {len(report)}")
    print(f"Failed checks: {(report['status'] == 'FAIL').sum()}")
