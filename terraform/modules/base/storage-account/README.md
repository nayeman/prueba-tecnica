# Módulo Base — Storage Account (ADLS Gen2)

Despliega una cuenta Azure Data Lake Storage Gen2 (`is_hns_enabled = true`) con contenedores privados.

## Inputs

| Nombre | Tipo | Default | Descripción |
|---|---|---|---|
| `name` | `string` | — | Nombre único global (3-24 minúsculas/números) |
| `resource_group_name` | `string` | — | Resource Group destino |
| `location` | `string` | — | Región Azure |
| `account_tier` | `string` | `"Standard"` | Tier de rendimiento |
| `replication_type` | `string` | `"LRS"` | Estrategia de replicación |
| `containers` | `list(string)` | `["raw", "curated", "output"]` | Contenedores privados |
| `tags` | `map(string)` | `{}` | Etiquetas Azure |

## Outputs

| Nombre | Descripción |
|---|---|
| `id` | ID del recurso Storage Account |
| `name` | Nombre de la cuenta |
| `primary_dfs_endpoint` | Endpoint DFS de ADLS Gen2 |

## Ejemplo mínimo

```hcl
module "storage" {
  source              = "../../base/storage-account"
  name                = "stcostintdev0001"
  resource_group_name = module.resource_group.name
  location            = module.resource_group.location
  tags                = local.base_tags
}
```
