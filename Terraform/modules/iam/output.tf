output "redshift_iam_role_arn" {
  description = "ARN of the Redshift Serverless S3 access IAM role"
  value       = aws_iam_role.redshift_s3_access.arn
}

output "redshift_iam_role_name" {
  description = "Name of the Redshift Serverless S3 access IAM role"
  value       = aws_iam_role.redshift_s3_access.name
}

output "redshift_iam_role_id" {
  description = "Unique ID of the Redshift Serverless S3 access IAM role"
  value       = aws_iam_role.redshift_s3_access.id
}