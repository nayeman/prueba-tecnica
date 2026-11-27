variable "environment" {
  description = "Entorno de despliegue (dev, qa, uat, prod, dr)"
  type        = string
}

variable "project_name" {
  description = "Nombre del proyecto"
  type        = string
}

variable "owner_email" {
  description = "Correo del responsable"
  type        = string
}

variable "cost_center" {
  description = "Centro de costos (CC-XXXXXX)"
  type        = string
}

variable "location" {
  description = "Región Azure"
  type        = string
}

variable "resource_group_name" {
  description = "Resource Group destino"
  type        = string
}

variable "container_app_name" {
  description = "Prefijo de la Container App"
  type        = string
}

variable "acr_name_prefix" {
  description = "Prefijo del Azure Container Registry"
  type        = string
}

variable "storage_account_prefix" {
  description = "Prefijo de la Storage Account"
  type        = string
}

variable "image_tag" {
  description = "Tag de imagen Docker en ACR"
  type        = string
  default     = ""
}

variable "azure_openai_api_version" {
  description = "Versión de la API de Azure OpenAI"
  type        = string
  default     = "2025-04-01-preview"
}

variable "openai_model_name" {
  description = "Modelo Azure OpenAI"
  type        = string
  default     = "gpt-4.1-mini"
}

variable "openai_model_version" {
  description = "Versión del modelo Azure OpenAI"
  type        = string
  default     = "2025-04-14"
}

variable "openai_capacity" {
  description = "Capacidad TPM del deployment"
  type        = number
  default     = 10
}

variable "min_replicas" {
  description = "Réplicas mínimas"
  type        = number
  default     = 0
}

variable "max_replicas" {
  description = "Réplicas máximas"
  type        = number
  default     = 2
}

variable "alerts_enabled" {
  description = "Habilita alertas en Log Analytics"
  type        = bool
  default     = false
}

variable "alert_email" {
  description = "Correo destino de alertas"
  type        = string
  default     = ""
}
