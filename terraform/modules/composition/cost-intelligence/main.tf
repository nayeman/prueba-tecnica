locals {
  suffix    = random_string.suffix.result
  kv_suffix = random_string.kv_suffix.result
  app_image = var.image_tag != "" ? "${module.acr.login_server}/${var.project_name}:${var.image_tag}" : ""
}

resource "random_string" "suffix" {
  length  = 4
  lower   = true
  upper   = false
  numeric = true
  special = false
}

resource "random_string" "kv_suffix" {
  length  = 6
  lower   = true
  upper   = false
  numeric = true
  special = false
}

data "azurerm_client_config" "current" {}

module "resource_group" {
  source = "../../base/resource-group"

  name     = var.resource_group_name
  location = var.location
  tags     = local.base_tags
}

module "storage" {
  source = "../../base/storage-account"

  name                = "${var.storage_account_prefix}${var.environment}${local.suffix}"
  resource_group_name = module.resource_group.name
  location            = module.resource_group.location
  containers          = ["raw", "curated", "output"]
  tags = merge(local.base_tags, local.security_tags, {
    ContainsSecrets = "False"
    Description     = "Data Lake Gen2 (raw, curated, output) — ${var.project_name} ${var.environment}"
  })
}

module "acr" {
  source = "../../base/container-registry"

  name                = "${var.acr_name_prefix}${var.environment}${local.suffix}"
  resource_group_name = module.resource_group.name
  location            = module.resource_group.location
  tags                = local.base_tags
}

module "identity" {
  source = "../../base/user-assigned-identity"

  name                = "id-${var.container_app_name}-${var.environment}"
  resource_group_name = module.resource_group.name
  location            = module.resource_group.location
  tags                = local.base_tags
}

module "key_vault" {
  source = "../../base/key-vault"

  name                     = "kvcost${var.environment}${local.kv_suffix}"
  tenant_id                = data.azurerm_client_config.current.tenant_id
  resource_group_name      = module.resource_group.name
  location                 = module.resource_group.location
  purge_protection_enabled = var.environment == "prod"
  tags = merge(local.base_tags, local.security_tags, {
    Description = "Bóveda de secretos — ${var.project_name} ${var.environment}"
  })
}

module "azure_openai" {
  source = "../../base/azure-openai"

  name                  = "oai-${var.project_name}-${var.environment}-${local.suffix}"
  resource_group_name   = module.resource_group.name
  location              = module.resource_group.location
  custom_subdomain_name = "oai-${var.project_name}-${var.environment}-${local.suffix}"
  model_name            = var.openai_model_name
  model_version         = var.openai_model_version
  capacity              = var.openai_capacity
  tags                  = local.base_tags
}

module "monitoring" {
  source = "../../base/monitoring"

  name                = "law-${var.project_name}-${var.environment}"
  resource_group_name = module.resource_group.name
  location            = module.resource_group.location
  container_app_name  = "${var.container_app_name}-${var.environment}"
  alerts_enabled      = var.alerts_enabled
  alert_email         = var.alert_email
  alert_short_name    = "costint"
  tags                = local.base_tags
}

resource "azurerm_role_assignment" "acr_pull" {
  scope                = module.acr.id
  role_definition_name = "AcrPull"
  principal_id         = module.identity.principal_id
}

resource "azurerm_role_assignment" "key_vault_secrets_user" {
  scope                = module.key_vault.id
  role_definition_name = "Key Vault Secrets User"
  principal_id         = module.identity.principal_id
}

resource "azurerm_role_assignment" "azure_openai_user" {
  scope                = module.azure_openai.id
  role_definition_name = "Cognitive Services OpenAI User"
  principal_id         = module.identity.principal_id
}

resource "azurerm_role_assignment" "storage_blob_contributor" {
  scope                = module.storage.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = module.identity.principal_id
}

module "container_app" {
  source = "../../base/container-apps"

  name                       = "${var.container_app_name}-${var.environment}"
  environment_name           = "cae-${var.project_name}-${var.environment}"
  resource_group_name        = module.resource_group.name
  location                   = module.resource_group.location
  log_analytics_workspace_id = module.monitoring.workspace_resource_id
  image                      = local.app_image
  registry_server            = module.acr.login_server
  registry_identity_id       = module.identity.id
  min_replicas               = var.min_replicas
  max_replicas               = var.max_replicas
  ingress_port               = 8501
  health_path                = "/health"

  plain_envs = {
    APP_ENVIRONMENT          = var.environment
    AZURE_CLIENT_ID          = module.identity.client_id
    AZURE_OPENAI_ENDPOINT    = module.azure_openai.endpoint
    AZURE_OPENAI_API_VERSION = var.azure_openai_api_version
    AZURE_STORAGE_ACCOUNT    = module.storage.name
    LLM_MODEL_ID             = "azure_openai:${var.openai_model_name}"
  }

  tags = local.base_tags

  depends_on = [
    azurerm_role_assignment.acr_pull,
    azurerm_role_assignment.key_vault_secrets_user,
    azurerm_role_assignment.azure_openai_user,
    azurerm_role_assignment.storage_blob_contributor,
  ]
}
