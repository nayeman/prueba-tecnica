variable "name" {
  description = "Nombre globalmente único del Key Vault"
  type        = string
}

variable "location" {
  description = "Región Azure"
  type        = string
}

variable "resource_group_name" {
  description = "Resource Group donde se despliega"
  type        = string
}

variable "tenant_id" {
  description = "Tenant Entra ID asociado al Key Vault"
  type        = string
}

variable "purge_protection_enabled" {
  description = "Habilita protección contra purga en Key Vault (false en dev para permitir limpieza total)"
  type        = bool
  default     = false
}

variable "tags" {
  description = "Etiquetas aplicadas al recurso"
  type        = map(string)
  default     = {}
}
