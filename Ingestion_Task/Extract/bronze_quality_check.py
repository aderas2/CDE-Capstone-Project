"""
Validate the local Bronze layer across all three source systems.

Run from the project root:
    python -m Ingestion_Task.Extract.bronze_quality_check

Parquet validation uses the PyArrow engine explicitly. The Airflow image
must use PyArrow 19.0.1 or later because PyArrow 19.0.0 has a known
Parquet size-statistics reader bug that can raise:
    Repetition level histogram size mismatch
"""

from pathlib import Path
import logging

import pandas as pd
import pyarrow

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BRONZE_PATH = PROJECT_ROOT / "Data_Lake" / "Bronze"
REPORT_PATH = BRONZE_PATH / "bronze_quality_report.csv"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)

RESULTS = []

def record_result(source, file_path, status, details):
    """Append one validation result using a Bronze-relative file path."""
    try:
        relative_file = str(Path(file_path).relative_to(BRONZE_PATH))
    except ValueError:
        relative_file = str(file_path)

    RESULTS.append({
        "source": source,
        "file": relative_file,
        "status": status,
        "details": str(details),
    })

def validate_parquet_folder(source, folder):
    """Read every Parquet file fully so page/row-group errors are detected."""
    if not folder.exists():
        record_result(source, folder, "FAIL", "Source folder does not exist.")
        return

    files = sorted(folder.rglob("*.parquet"))
    if not files:
        record_result(source, folder, "FAIL", "No Parquet files found.")
        return

    logger.info("%s: validating %s Parquet files", source, len(files))

    for file_path in files:
        try:
            # Explicitly use PyArrow so validation matches the engine used
            # by the Silver and Gold transformations.
            df = pd.read_parquet(file_path, engine="pyarrow")

            if df.empty:
                status = "WARNING"
                details = (
                    f"Empty Parquet file; {len(df.columns)} columns; "
                    f"PyArrow {pyarrow.__version__}."
                )
            else:
                status = "PASS"
                details = (
                    f"{len(df):,} rows, {len(df.columns)} columns; "
                    f"PyArrow {pyarrow.__version__}."
                )

            record_result(source, file_path, status, details)

        except Exception as exc:
            logger.exception("Parquet validation failed: %s", file_path)
            record_result(
                source,
                file_path,
                "FAIL",
                f"{type(exc).__name__}: {exc}",
            )

def validate_excel_folder(source, folder):
    """Check that each workbook opens and contains readable worksheets."""
    if not folder.exists():
        record_result(source, folder, "FAIL", "Source folder does not exist.")
        return

    files = sorted(folder.glob("*.xlsx"))
    if not files:
        record_result(source, folder, "FAIL", "No Excel workbooks found.")
        return

    for file_path in files:
        try:
            with pd.ExcelFile(file_path, engine="openpyxl") as workbook:
                if not workbook.sheet_names:
                    record_result(
                        source,
                        file_path,
                        "WARNING",
                        "Workbook contains no worksheets.",
                    )
                    continue

                # Read each sheet to verify that workbook contents are
                # accessible, not merely that the workbook header opens.
                sheet_rows = []
                for sheet_name in workbook.sheet_names:
                    sheet_df = pd.read_excel(
                        workbook,
                        sheet_name=sheet_name,
                        engine="openpyxl",
                    )
                    sheet_rows.append(
                        f"{sheet_name}: {len(sheet_df):,} rows"
                    )

                record_result(
                    source,
                    file_path,
                    "PASS",
                    (
                        f"{len(workbook.sheet_names)} readable worksheets; "
                        + "; ".join(sheet_rows)
                    ),
                )

        except Exception as exc:
            logger.exception("Excel validation failed: %s", file_path)
            record_result(
                source,
                file_path,
                "FAIL",
                f"{type(exc).__name__}: {exc}",
            )

def main():
    RESULTS.clear()

    print("\nBRONZE DATA QUALITY VALIDATION")
    print("=" * 75)
    print(f"Project root: {PROJECT_ROOT}")
    print(f"PyArrow version: {pyarrow.__version__}")

    if tuple(int(part) for part in pyarrow.__version__.split(".")[:2]) < (19, 0):
        raise RuntimeError(
            "PyArrow 19.0.1 or later is required for this pipeline. "
            f"Detected: {pyarrow.__version__}"
        )
    if pyarrow.__version__ == "19.0.0":
        raise RuntimeError(
            "PyArrow 19.0.0 is not supported because of a known Parquet "
            "size-statistics reader bug. Install PyArrow 19.0.1 or later."
        )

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

    report = pd.DataFrame(
        RESULTS,
        columns=["source", "file", "status", "details"],
    )

    if report.empty:
        print("No validation results were generated.")
        raise SystemExit(1)

    print("\nVALIDATION RESULTS")
    print("-" * 75)
    print(report.to_string(index=False))

    print("\nSUMMARY")
    print("-" * 75)
    print(report.groupby(["source", "status"]).size().to_string())

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    report.to_csv(REPORT_PATH, index=False)

    failed = int((report["status"] == "FAIL").sum())
    warnings = int((report["status"] == "WARNING").sum())

    print(f"\nTotal checks: {len(report)}")
    print(f"Failed checks: {failed}")
    print(f"Warnings: {warnings}")
    print(f"Report saved to: {REPORT_PATH}")

    if failed:
        print("\nBRONZE VALIDATION FAILED.")
        raise SystemExit(1)

    print("\nBRONZE VALIDATION COMPLETED WITHOUT FAILURES.")

if __name__ == "__main__":
    main()
