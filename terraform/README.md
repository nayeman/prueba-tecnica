# Terraform — Construction Cost Intelligence (Azure)

Infraestructura modular en Azure para el sistema de estimación de costos operativos y Agente de IA, siguiendo los estándares `EST-TF-001` (estructura en capas) y `EST-TF-002` (etiquetado y seguridad).

## Estructura

```text
terraform/
├── modules/
│   ├── base/                       # Módulos genéricos por servicio Azure
│   │   ├── resource-group/
│   │   ├── storage-account/        # ADLS Gen2 (contenedores raw, curated, output)
│   │   ├── container-registry/     # ACR para imagen Docker de pipeline + Streamlit
│   │   ├── user-assigned-identity/ # Identidad administrada (sin claves en código)
│   │   ├── key-vault/              # Bóveda de secretos (RBAC habilitado)
│   │   ├── azure-openai/           # Deployment LLM (gpt-4.1-mini)
│   │   ├── monitoring/             # Log Analytics + alertas de Container Apps
│   │   └── container-apps/         # Agente Streamlit (puerto 8501, scale-to-zero en dev)
│   └── composition/
│       └── cost-intelligence/      # Orquestación, tags.tf y permisos RBAC
└── environments/
    ├── dev/
    ├── stg/
    └── prod/
```

## Validación y despliegue

```bash
# Formateo estándar
terraform -chdir=terraform fmt -recursive

# Validación sin backend remoto
terraform -chdir=terraform/environments/dev init -backend=false
terraform -chdir=terraform/environments/dev validate

# Planificación con tfvars local (copiar desde terraform.tfvars.example)
cp terraform/environments/dev/terraform.tfvars.example terraform/environments/dev/terraform.tfvars
terraform -chdir=terraform/environments/dev plan -var-file=terraform.tfvars
```

> **Seguridad:** Los archivos `*.tfvars`, `*.tfstate*` y `.terraform/` están excluidos en `.gitignore`. Ningún secreto debe escribirse en `.tfvars`; los secretos de runtime van en Azure Key Vault.
