
terraform {
  required_providers {
    snowflake = {
      source  = "snowflakedb/snowflake"
      version = "2.25.0"
    }
  }
}

resource "snowflake_database" "cdebite" {
  name    = var.database_name
  comment = "CDEBite data engineering capstone analytics database"
}

resource "snowflake_warehouse" "cdebite" {
  name                = var.warehouse_name
  warehouse_type      = "STANDARD"
  warehouse_size      = "XSMALL"
  auto_suspend        = 60
  auto_resume         = false
  initially_suspended = true

  comment = "CDEBite transformation warehouse managed by Terraform"
}

resource "snowflake_schema" "raw" {
  database = snowflake_database.cdebite.name
  name     = "RAW"
  comment  = "Raw source data ingested from CDEBite systems"
}

resource "snowflake_schema" "staging" {
  database = snowflake_database.cdebite.name
  name     = "STAGING"
  comment  = "Cleaned and standardized CDEBite data"
}

resource "snowflake_schema" "marts" {
  database = snowflake_database.cdebite.name
  name     = "MARTS"
  comment  = "Dimensional models and analytics-ready data"
}
