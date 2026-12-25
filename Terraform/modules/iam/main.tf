# Redshift Serverless trust policy
data "aws_iam_policy_document" "redshift_assume_role" {
  statement {
    effect  = "Allow"
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["redshift.amazonaws.com"]
    }
  }
}

# IAM role assumed by Redshift Serverless
resource "aws_iam_role" "redshift_s3_access" {
  name               = "${lower(var.project_name)}-${lower(var.environment)}-redshift-s3-role"
  assume_role_policy = data.aws_iam_policy_document.redshift_assume_role.json

  tags = {
    Project     = var.project_name
    Environment = var.environment
    ManagedBy   = "Terraform"
  }
}

# Least-privilege S3 access policy
data "aws_iam_policy_document" "redshift_s3_access" {
  statement {
    sid       = "ListCDEBiteDataLake"
    effect    = "Allow"
    actions   = ["s3:ListBucket"]
    resources = [var.data_lake_bucket_arn]

    condition {
      test     = "StringLike"
      variable = "s3:prefix"
      values   = ["cdebite", var.data_lake_prefix]
    }
  }

  statement {
    sid    = "ReadCDEBiteDataLakeObjects"
    effect = "Allow"

    actions = [
      "s3:GetObject"
    ]

    resources = [
      "${var.data_lake_bucket_arn}/${var.data_lake_prefix}"
    ]
  }
}

resource "aws_iam_role_policy" "redshift_s3_access" {
  name   = "${lower(var.project_name)}-${lower(var.environment)}-s3-read-policy"
  role   = aws_iam_role.redshift_s3_access.id
  policy = data.aws_iam_policy_document.redshift_s3_access.json
}