terraform {
  required_providers {
    snowflake = {
      source  = "snowflakedb/snowflake"
      version = "2.25.0"
    }
  }
}


terraform {
  required_version = ">= 1.10.0"

  backend "s3" {
    bucket       = "cdebite-terraform-state-capstone-project"
    key          = "dev/terraform.tfstate"
    region       = "eu-central-1"
    encrypt      = true
    use_lockfile = true
  }

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }

    snowflake = {
      source  = "snowflakedb/snowflake"
      version = "2.25.0"
    }
  }
}

provider "aws" {
  region = "eu-central-1"

  default_tags {
    tags = {
      Project     = "CDEBite"
      Environment = "Development"
      ManagedBy   = "Terraform"
    }
  }
}

provider "snowflake" {
  organization_name = "AVUCSWH"
  account_name      = "UO84831"
  user              = "TERRAFORM_SVC"
  role              = "SYSADMIN"

  authenticator = "SNOWFLAKE_JWT"
  private_key   = file(pathexpand("~/.snowflake/terraform_key.p8"))
}


module "snowflake" {
  source = "../../modules/snowflake"

  database_name  = "CDEBITE_DB"
  warehouse_name = "CDEBITE_TRANSFORM_WH"
}
