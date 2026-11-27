variable "name" {
  description = "Nombre de la Container App"
  type        = string
}

variable "environment_name" {
  description = "Nombre del Container App Environment"
  type        = string
}

variable "resource_group_name" {
  description = "Resource Group donde se despliega"
  type        = string
}

variable "location" {
  description = "Región Azure"
  type        = string
}

variable "log_analytics_workspace_id" {
  description = "ID del Log Analytics Workspace que recibe los logs"
  type        = string
  default     = null
}

variable "image" {
  description = "Imagen del contenedor; vacío = no crear aún la Container App"
  type        = string
  default     = ""
}

variable "container_cpu" {
  description = "CPU asignada al contenedor"
  type        = number
  default     = 0.5
}

variable "container_memory" {
  description = "Memoria asignada al contenedor"
  type        = string
  default     = "1Gi"
}

variable "registry_server" {
  description = "Login server del Azure Container Registry"
  type        = string
}

variable "registry_identity_id" {
  description = "ID de la identidad administrada con AcrPull"
  type        = string
}

variable "secret_refs" {
  description = "Mapa nombre_secreto -> URI versionless de Key Vault"
  type        = map(string)
  default     = {}
}

variable "secret_envs" {
  description = "Mapa variable_entorno -> nombre_secreto"
  type        = map(string)
  default     = {}
}

variable "plain_envs" {
  description = "Mapa variable_entorno -> valor plano no sensible"
  type        = map(string)
  default     = {}
}

variable "min_replicas" {
  description = "Réplicas mínimas (0 habilita scale-to-zero)"
  type        = number
  default     = 0
}

variable "max_replicas" {
  description = "Réplicas máximas"
  type        = number
  default     = 2
}

variable "ingress_port" {
  description = "Puerto interno y de ingress"
  type        = number
  default     = 8501
}

variable "health_path" {
  description = "Ruta HTTP para liveness y readiness probes"
  type        = string
  default     = "/_stcore/health"
}

variable "tags" {
  description = "Etiquetas aplicadas a los recursos"
  type        = map(string)
  default     = {}
}
