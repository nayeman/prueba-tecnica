# Módulo de Composición — Cost Intelligence

Orquesta los módulos base de Azure para **Construction Cost Intelligence** (almacenamiento de series y pronósticos en ADLS Gen2, agente conversacional en Container Apps + Azure OpenAI, registro en ACR, secretos en Key Vault y observabilidad en Log Analytics), con permisos RBAC por identidad administrada.

## Inputs principales

| Nombre | Tipo | Default | Descripción |
|---|---|---|---|
| `environment` | `string` | — | `dev`, `qa`, `uat`, `prod`, `dr` |
| `project_name` | `string` | — | Nombre del proyecto (`cost-intelligence`) |
| `owner_email` | `string` | — | Responsable técnico/negocio |
| `cost_center` | `string` | — | Centro de costos `CC-XXXXXX` |
| `location` | `string` | `"brazilsouth"` | Región Azure |
| `resource_group_name` | `string` | — | Resource Group |
| `container_app_name` | `string` | — | Prefijo de Container App |
| `acr_name_prefix` | `string` | — | Prefijo de ACR |
| `storage_account_prefix` | `string` | — | Prefijo de Storage Account |
| `image_tag` | `string` | `""` | Tag Docker (vacío omite crear Container App) |

## Outputs

- `resource_group_name`, `storage_account_name`, `acr_login_server`, `key_vault_name`, `azure_openai_endpoint`, `container_app_fqdn`, `log_analytics_workspace_id`.

## Ejemplo desde `environments/dev/main.tf`

```hcl
module "cost_intelligence" {
  source = "../../modules/composition/cost-intelligence"

  environment            = var.environment
  project_name           = var.project_name
  owner_email            = var.owner_email
  cost_center            = var.cost_center
  location               = var.location
  resource_group_name    = var.resource_group_name
  container_app_name     = var.container_app_name
  acr_name_prefix        = var.acr_name_prefix
  storage_account_prefix = var.storage_account_prefix
  image_tag              = var.image_tag
}
```
