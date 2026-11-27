variable "name" {
  description = "Nombre único global de la cuenta de almacenamiento (3-24 caracteres minúsculos/números)"
  type        = string
}

variable "resource_group_name" {
  description = "Nombre del Resource Group destino"
  type        = string
}

variable "location" {
  description = "Región Azure"
  type        = string
}

variable "account_tier" {
  description = "Nivel de rendimiento de la cuenta (Standard o Premium)"
  type        = string
  default     = "Standard"
}

variable "replication_type" {
  description = "Tipo de replicación (LRS, GRS, ZRS)"
  type        = string
  default     = "LRS"
}

variable "containers" {
  description = "Lista de contenedores privados a crear en ADLS Gen2"
  type        = list(string)
  default     = ["raw", "curated", "output"]
}

variable "tags" {
  description = "Etiquetas aplicadas al recurso"
  type        = map(string)
  default     = {}
}
