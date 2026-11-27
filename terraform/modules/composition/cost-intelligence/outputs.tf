output "resource_group_name" {
  description = "Resource Group desplegado"
  value       = module.resource_group.name
}

output "storage_account_name" {
  description = "Nombre de la cuenta ADLS Gen2"
  value       = module.storage.name
}

output "acr_login_server" {
  description = "Login server del ACR"
  value       = module.acr.login_server
}

output "key_vault_name" {
  description = "Nombre del Key Vault"
  value       = module.key_vault.name
}

output "azure_openai_endpoint" {
  description = "Endpoint de Azure OpenAI"
  value       = module.azure_openai.endpoint
}

output "container_app_fqdn" {
  description = "FQDN público del Agente Streamlit en Container Apps"
  value       = module.container_app.fqdn
}

output "log_analytics_workspace_id" {
  description = "Customer ID del Log Analytics Workspace"
  value       = module.monitoring.workspace_id
}
