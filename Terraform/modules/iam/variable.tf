variable "project_name" {
  description = "Name of the data engineering project"
  type        = string
  default     = "CDEBite"
}

variable "environment" {
  description = "Deployment environment"
  type        = string
  default     = "Development"
}

variable "aws_region" {
  description = "AWS deployment region"
  type        = string
  default     = "eu-central-1"
}

variable "data_lake_bucket_arn" {
  description = "ARN of the existing CDEBite S3 data lake bucket"
  type        = string
}

variable "data_lake_prefix" {
  description = "S3 prefix accessible to the Redshift role"
  type        = string
  default     = "cdebite/*"
}