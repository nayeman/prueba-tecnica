variable "environment" {
  description = "Entorno de despliegue (dev, qa, uat, prod, dr)"
  type        = string
  validation {
    condition     = contains(["dev", "qa", "uat", "prod", "dr"], var.environment)
    error_message = "Permitidos: dev, qa, uat, prod, dr."
  }
}

variable "project_name" {
  description = "Nombre del proyecto (ej. cost-intelligence)"
  type        = string
}

variable "owner_email" {
  description = "Correo del responsable técnico o de negocio"
  type        = string
}

variable "cost_center" {
  description = "Centro de costos. Formato: CC-XXXXXX"
  type        = string
  validation {
    condition     = can(regex("^CC-[0-9]{4,6}$", var.cost_center))
    error_message = "CostCenter debe ser CC-XXXXXX (4-6 dígitos)."
  }
}

variable "location" {
  description = "Región Azure de despliegue"
  type        = string
  default     = "brazilsouth"
}

variable "resource_group_name" {
  description = "Nombre del Resource Group"
  type        = string
}

variable "container_app_name" {
  description = "Nombre de la Container App del Agente de IA"
  type        = string
}

variable "acr_name_prefix" {
  description = "Prefijo alfanumérico del Azure Container Registry"
  type        = string
}

variable "storage_account_prefix" {
  description = "Prefijo alfanumérico de la Storage Account ADLS Gen2"
  type        = string
}

variable "image_tag" {
  description = "Tag de imagen Docker en ACR (vacío omite crear Container App)"
  type        = string
  default     = ""
}

variable "azure_openai_api_version" {
  description = "Versión de la API de Azure OpenAI usada por el agente"
  type        = string
  default     = "2025-04-01-preview"
}

variable "openai_model_name" {
  description = "Nombre del modelo Azure OpenAI a desplegar"
  type        = string
  default     = "gpt-4.1-mini"
}

variable "openai_model_version" {
  description = "Versión del modelo Azure OpenAI"
  type        = string
  default     = "2025-04-14"
}

variable "openai_capacity" {
  description = "Capacidad TPM (miles de tokens/min) del deployment"
  type        = number
  default     = 10
}

variable "min_replicas" {
  description = "Réplicas mínimas de Container App (0 = scale to zero en dev)"
  type        = number
  default     = 0
}

variable "max_replicas" {
  description = "Réplicas máximas de Container App"
  type        = number
  default     = 2
}

variable "alerts_enabled" {
  description = "Habilita alertas en Log Analytics"
  type        = bool
  default     = false
}

variable "alert_email" {
  description = "Correo destino de alertas operativas"
  type        = string
  default     = ""
}
