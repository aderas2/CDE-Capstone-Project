
variable "database_name" {
  description = "Name of the CDEBite analytics database"
  type        = string
  default     = "CDEBITE_DB"
}

variable "warehouse_name" {
  description = "Name of the CDEBite transformation warehouse"
  type        = string
  default     = "CDEBITE_TRANSFORM_WH"
}
