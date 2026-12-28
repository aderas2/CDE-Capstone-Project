
output "database_name" {
  description = "Created Snowflake database name"
  value       = snowflake_database.cdebite.name
}

output "warehouse_name" {
  description = "Created Snowflake warehouse name"
  value       = snowflake_warehouse.cdebite.name
}

output "raw_schema_name" {
  value = snowflake_schema.raw.name
}

output "staging_schema_name" {
  value = snowflake_schema.staging.name
}

output "marts_schema_name" {
  value = snowflake_schema.marts.name
}
