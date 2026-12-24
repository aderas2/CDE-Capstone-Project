
from datetime import timedelta
import os
import pendulum

from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.empty import EmptyOperator


# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = "/opt/airflow"
INGESTION_ROOT = f"{PROJECT_ROOT}/Ingestion_Task"


default_args = {
    "owner": "cdebite-data-engineering",
    "depends_on_past": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
    "email": [os.getenv("AIRFLOW__SMTP__SMTP_USER")],
    "email_on_failure": True,
    "email_on_retry": False,
}



# --------------------------------------------------
# SCRIPT EXECUTION HELPER
# --------------------------------------------------


def run_script(task_id, script_path):
    return BashOperator(
        task_id=task_id,
        bash_command=f"python -u {INGESTION_ROOT}/{script_path}",
        cwd=PROJECT_ROOT,
        execution_timeout=timedelta(hours=2),
    )


# --------------------------------------------------
# DAG DEFINITION
# --------------------------------------------------

with DAG(
    dag_id="cdebite_data_pipeline",
    description="End-to-end CDEBite Bronze, Silver and Gold data pipeline",
    default_args=default_args,
    start_date=pendulum.datetime(2026, 12, 23, tz="UTC"),
    schedule="0 2 * * *",
    catchup=False,
    max_active_runs=1,
    max_active_tasks=4,
    tags=["CDEBite", "Data Engineering", "Bronze", "Silver", "Gold"],
) as dag:

    start_pipeline = EmptyOperator(
        task_id="start_pipeline"
    )

    # --------------------------------------------------
    # 1. BRONZE INGESTION
    # --------------------------------------------------

    bronze_superbase = run_script(
        "bronze_superbase_ingestion",
        "Extract/bronze.py"
    )

    bronze_s3 = run_script(
        "bronze_s3_ingestion",
        "Extract/s3_bronze.py"
    )

    bronze_google_drive = run_script(
        "bronze_google_drive_ingestion",
        "Extract/google.py"
    )

    bronze_quality_check = run_script(
        "bronze_quality_check",
        "Extract/bronze_quality_check.py"
    )

    # --------------------------------------------------
    # 2. SILVER TRANSFORMATIONS
    # --------------------------------------------------

    clean_users = run_script(
        "clean_users",
        "Transform/clean_users.py"
    )

    clean_restaurants = run_script(
        "clean_restaurants",
        "Transform/clean_restaurants.py"
    )

    clean_orders = run_script(
        "clean_orders",
        "Transform/clean_orders.py"
    )

    clean_order_items = run_script(
        "clean_order_items",
        "Transform/clean_order_items.py"
    )

    clean_payments = run_script(
        "clean_payments",
        "Transform/clean_payments.py"
    )

    clean_couriers = run_script(
        "clean_couriers",
        "Transform/clean_couriers.py"
    )

    validate_superbase_silver = run_script(
        "validate_superbase_silver",
        "Transform/validate_superbase_silver.py"
    )

    clean_app_events = run_script(
        "clean_app_events",
        "Transform/clean_app_events.py"
    )

    clean_driver_gps = run_script(
        "clean_driver_gps",
        "Transform/clean_driver_gps.py"
    )

    clean_google_drive = run_script(
        "clean_google_drive",
        "Transform/clean_google_drive.py"
    )

    silver_complete = EmptyOperator(
        task_id="silver_layer_complete"
    )

    # --------------------------------------------------
    # 3. GOLD FOLDER PREPARATION
    # --------------------------------------------------

    create_gold_folders = run_script(
        "create_gold_folders",
        "Transform/create_gold_folders.py"
    )

    # --------------------------------------------------
    # 4. SUPERBASE GOLD TRANSFORMATIONS
    # --------------------------------------------------

    dim_users = run_script(
        "build_dim_users",
        "Transform/build_dim_users.py"
    )

    dim_restaurants = run_script(
        "build_dim_restaurants",
        "Transform/build_dim_restaurants.py"
    )

    dim_couriers = run_script(
        "build_dim_couriers",
        "Transform/build_dim_couriers.py"
    )

    fact_orders = run_script(
        "build_fact_orders",
        "Transform/build_fact_orders.py"
    )

    fact_order_items = run_script(
        "build_fact_order_items",
        "Transform/build_fact_order_items.py"
    )

    fact_payments = run_script(
        "build_fact_payments",
        "Transform/build_fact_payments.py"
    )

    validate_superbase_gold = run_script(
        "validate_superbase_gold",
        "Transform/validate_superbase_gold.py"
    )

    # --------------------------------------------------
    # 5. S3 GOLD TRANSFORMATIONS
    # --------------------------------------------------

    fact_app_events = run_script(
        "build_fact_app_events",
        "Transform/build_fact_app_events.py"
    )

    fact_driver_gps = run_script(
        "build_fact_driver_gps_pings",
        "Transform/build_fact_driver_gps_pings.py"
    )

    # --------------------------------------------------
    # 6. GOOGLE DRIVE GOLD TRANSFORMATIONS
    # --------------------------------------------------

    google_drive_gold = run_script(
        "build_google_drive_gold",
        "Transform/build_google_drive_gold.py"
    )

    gold_sources_complete = EmptyOperator(
        task_id="all_gold_source_transformations_complete"
    )

    # --------------------------------------------------
    # 7. INTEGRATED ANALYTICS
    # --------------------------------------------------

    profile_relationships = run_script(
        "profile_gold_relationships",
        "Transform/profile_gold_relationships.py"
    )

    order_financial_reconciliation = run_script(
        "inspect_order_financial_reconciliation",
        "Transform/inspect_order_financial_reconciliation.py"
    )

    fact_order_financials = run_script(
        "build_fact_order_financials",
        "Transform/build_fact_order_financials.py"
    )

    inspect_all_gold = run_script(
        "inspect_all_gold",
        "Transform/inspect_all_gold.py"
    )

    validate_integrated_gold = run_script(
        "validate_integrated_gold",
        "Transform/validate_integrated_gold.py"
    )

    end_pipeline = EmptyOperator(
        task_id="pipeline_completed"
    )

    # --------------------------------------------------
    # 8. TASK DEPENDENCIES
    # --------------------------------------------------

    # Start and Bronze
    start_pipeline >> [
        bronze_superbase,
        bronze_s3,
        bronze_google_drive,
    ]

    [
        bronze_superbase,
        bronze_s3,
        bronze_google_drive,
    ] >> bronze_quality_check

    # Bronze to Silver
    bronze_quality_check >> [
        clean_users,
        clean_restaurants,
        clean_orders,
        clean_order_items,
        clean_payments,
        clean_couriers,
        clean_app_events,
        clean_driver_gps,
        clean_google_drive,
    ]

    # Superbase Silver validation
    [
        clean_users,
        clean_restaurants,
        clean_orders,
        clean_order_items,
        clean_payments,
        clean_couriers,
    ] >> validate_superbase_silver

    # All Silver transformations must finish
    [
        validate_superbase_silver,
        clean_app_events,
        clean_driver_gps,
        clean_google_drive,
    ] >> silver_complete

    # Silver to Gold
    silver_complete >> create_gold_folders

    # Superbase Gold
    create_gold_folders >> [
        dim_users,
        dim_restaurants,
        dim_couriers,
        fact_orders,
        fact_order_items,
        fact_payments,
    ]

    [
        dim_users,
        dim_restaurants,
        dim_couriers,
        fact_orders,
        fact_order_items,
        fact_payments,
    ] >> validate_superbase_gold

    # S3 Gold
    create_gold_folders >> [
        fact_app_events,
        fact_driver_gps,
    ]

    # Google Drive Gold
    create_gold_folders >> google_drive_gold

    # All Gold source transformations must finish
    [
        validate_superbase_gold,
        fact_app_events,
        fact_driver_gps,
        google_drive_gold,
    ] >> gold_sources_complete

    # Integrated analytics
    gold_sources_complete >> [
        profile_relationships,
        order_financial_reconciliation,
    ]

    [
        profile_relationships,
        order_financial_reconciliation,
    ] >> fact_order_financials

    fact_order_financials >> inspect_all_gold

    inspect_all_gold >> validate_integrated_gold

    validate_integrated_gold >> end_pipeline
