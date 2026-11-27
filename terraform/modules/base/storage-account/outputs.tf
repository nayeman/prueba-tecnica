output "id" {
  description = "ID de la Storage Account"
  value       = azurerm_storage_account.this.id
}

output "name" {
  description = "Nombre de la Storage Account"
  value       = azurerm_storage_account.this.name
}

output "primary_dfs_endpoint" {
  description = "Endpoint ADLS Gen2 (DFS)"
  value       = azurerm_storage_account.this.primary_dfs_endpoint
}
