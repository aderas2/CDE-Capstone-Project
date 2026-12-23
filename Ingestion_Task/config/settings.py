
"""
config settings for the CDEBite data engineering platform.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Resolve the project root from this file, not the terminal working directory.
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Load variables from the project's .env file.
load_dotenv(PROJECT_ROOT / ".env", override=False)

# Env config
ENVIRONMENT = os.getenv("ENVIRONMENT", "dev")

# AWS config
AWS_REGION = os.getenv("AWS_REGION", "eu-central-1")

# Source data config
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

# PostgreSQL config
SUPABASE_HOST = os.getenv("SUPABASE_HOST")
SUPABASE_PORT = int(os.getenv("SUPABASE_PORT", "5432"))
SUPABASE_DATABASE = os.getenv("SUPABASE_DATABASE", "postgres")
SUPABASE_USER = os.getenv("SUPABASE_USER")
SUPABASE_PASSWORD = os.getenv("SUPABASE_PASSWORD")
SUPABASE_SSLMODE = os.getenv("SUPABASE_SSLMODE", "require")

# Data extraction config
LOOKBACK_HOURS = int(os.getenv("LOOKBACK_HOURS", "48"))

S3_PARTITION_LOOKBACK_DAYS = int(
    os.getenv("S3_PARTITION_LOOKBACK_DAYS", "7")
)

# Logging config
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
