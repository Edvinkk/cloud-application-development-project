terraform {
  required_version = ">= 1.10.0"

  # Store the Terraform state file in S3
  backend "s3" {
    bucket       = "edvin-vehicle-tracker-tfstate-2026"
    key          = "vehicle-tracker/terraform.tfstate"
    region       = "us-east-1"
    encrypt      = true
    use_lockfile = true
  }
}