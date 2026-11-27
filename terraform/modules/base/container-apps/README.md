# Módulo base: container-apps

Crea un Container App Environment y, si `image` no está vacío, una Container App con secretos de Key Vault, variables de entorno, probes HTTP e ingress público.

## Inputs

| Nombre | Tipo | Obligatorio | Descripción |
|---|---|---|---|
| `name` | `string` | Sí | Nombre de la Container App |
| `environment_name` | `string` | Sí | Nombre del Environment |
| `resource_group_name` | `string` | Sí | Resource Group destino |
| `location` | `string` | Sí | Región Azure |
| `log_analytics_workspace_id` | `string` | No | ID del Log Analytics Workspace |
| `image` | `string` | No | Imagen; vacío = no crear aún la app |
| `container_cpu` | `number` | No | CPU (default `0.5`) |
| `container_memory` | `string` | No | Memoria (default `1Gi`) |
| `registry_server` | `string` | Sí | Login server del registry |
| `registry_identity_id` | `string` | Sí | Identidad administrada con rol `AcrPull` |
| `secret_refs` | `map(string)` | No | URI versionless de Key Vault por nombre de secreto |
| `secret_envs` | `map(string)` | No | Variables de entorno mapeadas a secretos |
| `plain_envs` | `map(string)` | No | Variables de entorno no sensibles |
| `min_replicas` | `number` | No | Réplicas mínimas (default `0`) |
| `max_replicas` | `number` | No | Réplicas máximas (default `2`) |
| `ingress_port` | `number` | No | Puerto interno e ingress (default `8501`) |
| `health_path` | `string` | No | Ruta de healthcheck (default `/_stcore/health`) |
| `tags` | `map(string)` | No | Etiquetas |

## Outputs

| Nombre | Descripción |
|---|---|
| `id` | ID de la Container App |
| `name` | Nombre de la Container App |
| `fqdn` | FQDN público |
| `environment_id` | ID del Environment |

## Ejemplo

```hcl
module "container_app" {
  source = "../../modules/base/container-apps"

  name                 = "ca-cost-agent-dev"
  environment_name     = "cae-cost-intelligence-dev"
  resource_group_name  = module.resource_group.name
  location             = module.resource_group.location
  image                = "${module.acr.login_server}/cost-intelligence:v1"
  registry_server      = module.acr.login_server
  registry_identity_id = module.identity.id
  ingress_port         = 8501
  health_path          = "/_stcore/health"
  plain_envs           = { APP_ENVIRONMENT = "dev" }
  tags                 = local.base_tags
}
```
