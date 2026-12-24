# CDE-Capstone-Project


# CDEBite Data Engineering Capstone

## 1. Project Overview

CDEBite is an on-demand food delivery platform operating in Portugal.

This project develops an end-to-end data engineering platform that integrates transactional data, application event streams, driver GPS data, and business reference files into a structured analytical data lake.

The platform implements a Bronze, Silver, and Gold architecture, with Apache Airflow orchestrating ingestion, transformation, and data quality validation.

## 2. Project Objectives

- Integrate data from multiple operational and business sources.
- Build a scalable and structured data lake.
- Preserve raw source data in the Bronze layer.
- Clean, standardise, deduplicate, and validate data in the Silver layer.
- Build analytical dimensions and fact datasets in the Gold layer.
- Reconcile order, payment, commission, and refund information.
- Automate pipeline execution and monitoring using Apache Airflow.
- Establish a foundation for cloud-based analytical processing.

## 3. Technology Stack

| Component | Technology |
|---|---|
| Programming | Python |
| Data Processing | Pandas, PyArrow |
| Transactional Database | Supabase PostgreSQL |
| Object Storage | AWS S3 |
| Business Files | Google Drive, Excel |
| Data Storage | Parquet |
| Workflow Orchestration | Apache Airflow 2.10.5 |
| Containerisation | Docker, Docker Compose |
| Metadata Database | PostgreSQL 13 |
| Version Control | Git, GitHub |
| Analytical Modelling | Python-based dimensional modelling |

## 4. Data Sources

### A. Supabase PostgreSQL

Transactional source tables:

- users
- restaurants
- orders
- order_items
- payments
- couriers

### B. AWS S3

Parquet event streams:

- app_events
- driver_gps_pings

Source data covers October 2026.

### C. Google Drive

Business reference workbooks:

- courier_shifts_incentives.xlsx
- marketing_campaigns_promos.xlsx
- restuarant_commission_contracts.xlsx
- support_refunds_disputes.xlsx

The original spelling of the restaurant contracts filename is retained.

## 5. Data Lake Architecture

The project uses a three-layer data architecture.

### Bronze Layer – Raw Data

Stores extracted source data with minimal modification.

Locations:

- Data_Lake/Bronze/Superbase
- Data_Lake/Bronze/S3
- Data_Lake/Bronze/Google_Drive

### Silver Layer – Cleaned and Standardised Data

Applies data cleaning, standardisation, deduplication, and source-level validation.

Locations:

- Data_Lake/Silver/Superbase
- Data_Lake/Silver/S3
- Data_Lake/Silver/Google_Drive

### Gold Layer – Analytical Data

Contains curated dimensions, facts, and integrated analytical datasets.

Core datasets include:

**Dimensions**
- dim_users
- dim_restaurants
- dim_couriers
- dim_marketing_campaigns

**Facts**
- fact_orders
- fact_order_items
- fact_payments
- fact_app_events
- fact_driver_gps_pings
- fact_courier_shifts
- fact_restaurant_commission_contracts
- fact_support_refunds_disputes

**Integrated Analytics**
- fact_order_financials

## 6. Data Pipeline Workflow

The pipeline follows this execution sequence:

1. Extract Supabase transactional data.
2. Extract AWS S3 event and GPS data.
3. Extract Google Drive business workbooks.
4. Run Bronze data quality checks.
5. Clean and standardise source datasets.
6. Validate the Silver layer.
7. Build Gold dimensions and fact datasets.
8. Validate source-level Gold transformations.
9. Profile integrated dataset relationships.
10. Reconcile order and payment information.
11. Build the integrated financial fact.
12. Inspect and validate all integrated Gold datasets.

The final validation task confirms the integrated Gold layer.

## 7. Apache Airflow Orchestration

The workflow is orchestrated using Apache Airflow.

**DAG ID:** `cdebite_data_pipeline`

**Schedule:** Daily at 02:00 UTC (03:00 West Africa Time).

**Execution settings:**
- Catchup: Disabled
- Maximum active DAG runs: 1
- Maximum active tasks: 4
- Task retries: 1
- Retry delay: 5 minutes
- Email notifications on failure: Enabled

The DAG supports manual execution through the Airflow web interface.

## 8. Project Results

The completed local pipeline has produced:

| Metric | Result |
|---|---:|
| Supabase source tables | 6 |
| Supabase records | 73,851 |
| S3 source objects | 62 |
| Google Drive workbooks | 4 |
| Google Drive records | 4,379 |
| Silver App Events records | 77,490 |
| Silver Driver GPS records | 79,241 |
| Gold datasets | 13 |
| Integrated Gold records | 15,500 |

The 13 Gold datasets comprise 12 source-level analytical datasets and one integrated financial fact.

### Financial Reconciliation

- 15,500 orders analysed.
- 14,402 orders with successful payments.
- 1,098 cancelled orders without successful payments.
- No multiple successful payments identified.
- No successful-payment amount differences identified.

### Integrated Financial Metrics

| Metric | Amount (EUR) |
|---|---:|
| Successful payments | 1,104,276.18 |
| Estimated commission | 231,986.47 |
| Approved refunds | 13,592.46 |
| Pending refunds | 13,540.63 |
| Net collected after approved refunds | 1,090,683.72 |

Estimated commission represents commission calculations, not business profit.

## 9. Data Quality and Validation

Validation activities include:

- Primary-key uniqueness and null checks.
- Foreign-key relationship validation.
- Duplicate record checks.
- Order-to-payment reconciliation.
- Order-to-order-item relationship checks.
- Restaurant contract matching.
- Marketing promotion matching.
- Refund and support ticket relationship checks.
- Integrated Gold financial reconciliation.

The integrated validation script completed successfully:

`ALL INTEGRATED GOLD VALIDATIONS PASSED.`

## 10. Project Structure

```text
CDE-Capstone-Project/
│
├── Ingestion_Task/
│   ├── Data_Source_Connectors/
│   ├── Extract/
│   ├── Transform/
│   └── settings.py
│
├── Data_Lake/
│   ├── Bronze/
│   ├── Silver/
│   └── Gold/
│
├── Airflow/
│   ├── dags/
│   │   └── cdebite_data_pipeline.py
│   ├── logs/
│   ├── plugins/
│   ├── config/
│   ├── Dockerfile
│   ├── docker-compose.yaml
│   └── requirements.txt
│
├── credentials/
│
├── .env
├── .gitignore
└── README.md
```

## 11. Running the Airflow Pipeline Locally

### Prerequisites

- Docker Desktop
- Docker Compose
- Python
- Configured source credentials and environment variables

### Start Airflow

Open PowerShell and navigate to the Airflow directory:

```powershell
cd Airflow
```

Start the services:

```powershell
docker compose up -d
```

Check service status:

```powershell
docker compose ps
```

Access the Airflow web interface:

`http://localhost:8080`

Locate the DAG:

`cdebite_data_pipeline`

Trigger a manual run from the Airflow interface.

### Stop Airflow

```powershell
docker compose down
```

This stops the containers without deleting the persistent database volume.

## 12. Configuration and Security

Sensitive configuration is stored in environment variables and excluded from version control.

Important files and directories that must not be committed include:

- `.env`
- `credentials/`
- `.venv/`
- Airflow runtime logs

Never publish database passwords, API keys, service-account credentials, or Gmail application passwords.

## 13. Current Project Status

**Completed:**
- Source system connectivity and ingestion.
- Bronze data extraction.
- Silver data cleaning and validation.
- Gold dimensional and fact transformations.
- Integrated financial reconciliation.
- Integrated Gold validation.
- Airflow Docker deployment.
- Automated DAG orchestration.
- Gmail SMTP notification configuration.
- Git version control.
- Pipeline health and execution monitoring.

**Future development:**
- Cloud deployment and production infrastructure.
- Amazon Redshift analytical warehouse.
- dbt-based transformation management.
- Infrastructure as Code using Terraform.
- CI/CD automation.
- Cloud monitoring and operational alerting.

---

## 14. Project Summary

The CDEBite Data Engineering Capstone demonstrates the development of an end-to-end data engineering pipeline integrating multiple operational data sources into a validated analytical data platform.

The completed local implementation provides automated ingestion, multi-layer data processing, dimensional modelling, financial reconciliation, data quality validation, and workflow orchestration.
