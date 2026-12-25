# Reference the existing CDEBite data lake bucket.
# Terraform will not create or modify this bucket.
data "aws_s3_bucket" "cdebite_data" {
  bucket = "cde-capstone-project"
}

# Existing data lake bucket name.
output "data_lake_bucket_name" {
  description = "Existing CDEBite S3 data lake bucket"
  value       = data.aws_s3_bucket.cdebite_data.bucket
}

# Existing data lake bucket ARN.
output "data_lake_bucket_arn" {
  description = "ARN of the existing CDEBite data lake bucket"
  value       = data.aws_s3_bucket.cdebite_data.arn
}