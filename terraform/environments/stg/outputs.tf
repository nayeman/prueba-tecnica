output "resource_group_name" {
  description = "Resource Group desplegado"
  value       = module.cost_intelligence.resource_group_name
}

output "storage_account_name" {
  description = "Nombre de la Storage Account ADLS Gen2"
  value       = module.cost_intelligence.storage_account_name
}

output "acr_login_server" {
  description = "Login server del ACR"
  value       = module.cost_intelligence.acr_login_server
}

output "key_vault_name" {
  description = "Nombre del Key Vault"
  value       = module.cost_intelligence.key_vault_name
}

output "azure_openai_endpoint" {
  description = "Endpoint de Azure OpenAI"
  value       = module.cost_intelligence.azure_openai_endpoint
}

output "container_app_fqdn" {
  description = "FQDN público del Agente Streamlit"
  value       = module.cost_intelligence.container_app_fqdn
}

output "log_analytics_workspace_id" {
  description = "Customer ID del Log Analytics Workspace"
  value       = module.cost_intelligence.log_analytics_workspace_id
}
