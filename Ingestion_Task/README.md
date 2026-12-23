# CDEBite Ingestion_Task

This package contains the source connectors, Bronze extraction functions, and
Silver/Gold transformation and validation scripts for the CDEBite capstone.

## Project layout

- `config/` — environment-backed application settings.
- `Data_Source_Connectors/` — Supabase PostgreSQL, AWS S3, and Google Drive clients.
- `Extract/` — source extraction into the local Bronze layer and Bronze checks.
- `Transform/` — Silver cleaning, Gold model construction, profiling, and validation.

The package expects the project-level `.env`, `credentials/`, and `Data_Lake/`
directories to remain outside this package, at the project root. Secrets and
service-account keys must not be committed to source control.

## Run source extraction from the project root

Activate the project's virtual environment, then run:

```powershell
python -m Ingestion_Task.Extract.bronze
python -m Ingestion_Task.Extract.s3_bronze
python -m Ingestion_Task.Extract.google
python -m Ingestion_Task.Extract.bronze_quality_check
```

These commands populate or validate:

- `Data_Lake/Bronze/Superbase/`
- `Data_Lake/Bronze/S3/`
- `Data_Lake/Bronze/Google_Drive/`

The PostgreSQL Bronze extractor writes timestamped Parquet snapshots.
The S3 extractor preserves the source key hierarchy and uses ETag, object size,
and modification time metadata to determine whether a local object is unchanged.
The Google Drive extractor follows paginated folder listings and refreshes the
Excel workbooks from the shared folder.

## Orchestration entry points

The extraction functions are callable from an Airflow DAG:

- `Ingestion_Task.Extract.bronze.load_to_bronze`
- `Ingestion_Task.Extract.s3_bronze.run_s3_extraction`
- `Ingestion_Task.Extract.google.extract_google_drive_files`

They can be wrapped as separate Airflow tasks so each source can be retried
independently. Keep source extraction separate from Silver/Gold transformation
tasks, and make downstream tasks depend on successful extraction and checks.

## Important operational notes

1. Run commands from the project root so Python resolves `Ingestion_Task`.
2. Keep `.env` and `credentials/` outside this package and excluded from Git.
3. The local Bronze/Silver/Gold folders are not included in this source package.
4. The previously validated Gold outputs and record counts are project execution
   results; this code archive alone does not re-run or independently prove them.
5. Before production deployment, add automated tests, structured run logging,
   retry/alert policies, and incremental PostgreSQL extraction using the source
   `updated_at` columns and an appropriate lookback strategy. The current
   PostgreSQL extractor intentionally performs full table snapshots.
