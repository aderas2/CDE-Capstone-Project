import os

# Env config
ENVIRONMENT = os.getenv("ENVIRONMENT", "dev")

# AWS config
AWS_REGION = os.getenv("AWS_REGION", "eu-central-1")

# S3 config
S3_SOURCE_BUCKET = os.getenv(
    "S3_SOURCE_BUCKET",
    "cde-capstone-project"
)

# Destination data lake config
S3_RAW_BUCKET = os.getenv(
    "S3_RAW_BUCKET",
    "cdebite-data-lake-dev"
)

S3_RAW_PREFIX = os.getenv("S3_RAW_PREFIX", "bronze")

# Data extraction config
LOOKBACK_HOURS = int(os.getenv("LOOKBACK_HOURS", "48"))

S3_PARTITION_LOOKBACK_DAYS = int(
    os.getenv("S3_PARTITION_LOOKBACK_DAYS", "7")
)

# Logging config
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
