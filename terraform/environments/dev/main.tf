terraform {
  required_version = ">= 1.5.0"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 3.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.0"
    }
  }

  backend "azurerm" {}
}

provider "azurerm" {
  features {}
}

module "cost_intelligence" {
  source = "../../modules/composition/cost-intelligence"

  environment              = var.environment
  project_name             = var.project_name
  owner_email              = var.owner_email
  cost_center              = var.cost_center
  location                 = var.location
  resource_group_name      = var.resource_group_name
  container_app_name       = var.container_app_name
  acr_name_prefix          = var.acr_name_prefix
  storage_account_prefix   = var.storage_account_prefix
  image_tag                = var.image_tag
  azure_openai_api_version = var.azure_openai_api_version
  openai_model_name        = var.openai_model_name
  openai_model_version     = var.openai_model_version
  openai_capacity          = var.openai_capacity
  min_replicas             = var.min_replicas
  max_replicas             = var.max_replicas
  alerts_enabled           = var.alerts_enabled
  alert_email              = var.alert_email
}
