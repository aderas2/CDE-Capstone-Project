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

