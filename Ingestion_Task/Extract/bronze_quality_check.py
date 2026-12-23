"""
Validate the local Bronze layer across all three source systems.

Run from the project root:
    python -m Ingestion_Task.Extract.bronze_quality_check
"""

from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BRONZE_PATH = PROJECT_ROOT / "Data_Lake" / "Bronze"

results = []


def record_result(source, file_path, status, details):
    results.append({
        "source": source,
        "file": str(file_path.relative_to(BRONZE_PATH)),
        "status": status,
        "details": details,
    })


def validate_parquet_folder(source, folder):
    if not folder.exists():
        record_result(source, folder, "FAIL", "Source folder does not exist.")
        return

    files = sorted(folder.rglob("*.parquet"))
    if not files:
        record_result(source, folder, "FAIL", "No Parquet files found.")
        return

    for file_path in files:
        try:
            df = pd.read_parquet(file_path)
            if df.empty:
                status = "WARNING"
                details = f"Empty Parquet file; {len(df.columns)} columns."
            else:
                status = "PASS"
                details = f"{len(df):,} rows, {len(df.columns)} columns."
            record_result(source, file_path, status, details)
        except Exception as exc:
            record_result(source, file_path, "FAIL", str(exc))


def validate_excel_folder(source, folder):
    if not folder.exists():
        record_result(source, folder, "FAIL", "Source folder does not exist.")
        return

    files = sorted(folder.glob("*.xlsx"))
    if not files:
        record_result(source, folder, "FAIL", "No Excel workbooks found.")
        return

    for file_path in files:
        try:
            workbook = pd.ExcelFile(file_path)
            if workbook.sheet_names:
                status = "PASS"
                details = f"{len(workbook.sheet_names)} worksheets: {', '.join(workbook.sheet_names)}"
            else:
                status = "WARNING"
                details = "Workbook contains no worksheets."
            record_result(source, file_path, status, details)
        except Exception as exc:
            record_result(source, file_path, "FAIL", str(exc))


def main():
    validate_parquet_folder(
        "Superbase",
        BRONZE_PATH / "Superbase",
    )
    validate_parquet_folder(
        "S3",
        BRONZE_PATH / "S3",
    )
    validate_excel_folder(
        "Google_Drive",
        BRONZE_PATH / "Google_Drive",
    )

    report = pd.DataFrame(results)

    print("\nBRONZE DATA QUALITY REPORT")
    print("=" * 75)

    if report.empty:
        print("No validation results were generated.")
        raise SystemExit(1)

    print(report.to_string(index=False))

    print("\nSUMMARY")
    print("-" * 75)
    print(report.groupby(["source", "status"]).size().to_string())

    output_path = BRONZE_PATH / "bronze_quality_report.csv"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    report.to_csv(output_path, index=False)

    failed = int((report["status"] == "FAIL").sum())
    warnings = int((report["status"] == "WARNING").sum())

    print(f"\nTotal checks: {len(report)}")
    print(f"Failed checks: {failed}")
    print(f"Warnings: {warnings}")
    print(f"Report saved to: {output_path}")

    if failed:
        print("\nBRONZE VALIDATION FAILED.")
        raise SystemExit(1)

    print("\nBRONZE VALIDATION COMPLETED WITHOUT FAILURES.")


if __name__ == "__main__":
    main()
