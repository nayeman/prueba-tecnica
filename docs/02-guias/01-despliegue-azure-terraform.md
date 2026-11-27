# Guía Paso a Paso — Despliegue en Azure con Terraform

Esta guía detalla cómo preparar, validar, desplegar y destruir de forma segura la infraestructura de **Construction Cost Intelligence** en Azure usando [`terraform/`](../../terraform/README.md), sin dejar recursos huérfanos ni secretos expuestos.

---

## 1. Prerrequisitos

- Cuenta de **Azure** activa con permisos de creación de recursos y asignación de roles (`User Access Administrator` o `Owner`).
- **Azure CLI** (`az`) y **Terraform** (`>= 1.5.0`).

```bash
az login
az account show
# Si tienes varias suscripciones:
az account set --subscription "<TU_SUBSCRIPTION_ID>"
```

---

## 2. Configurar el backend remoto (`.tfstate`)

Los entornos en `terraform/environments/{dev,stg,prod}/main.tf` declaran `backend "azurerm" {}` para evitar guardar estados locales con metadatos sensibles.

- **Opción A (Recomendada — estado remoto en Azure Storage):**
  1. Crea (una sola vez) un Resource Group y Storage Account con contenedor privado `tfstate`.
  2. Crea `terraform/backend.dev.hcl` (no se versiona):
     ```hcl
     resource_group_name  = "rg-tfstate"
     storage_account_name = "sttfstate<tu_sufijo>"
     container_name       = "tfstate"
     key                  = "cost-intelligence-dev.tfstate"
     use_azuread_auth     = true
     ```
- **Opción B (Prueba rápida sin backend remoto):**
  Si solo vas a probar localmente sin compartir estado, comenta temporalmente `backend "azurerm" {}` en `terraform/environments/dev/main.tf`.

---

## 3. Preparar variables locales (`terraform.tfvars`)

Copia la plantilla del entorno que vas a desplegar:

```bash
cp terraform/environments/dev/terraform.tfvars.example terraform/environments/dev/terraform.tfvars
```

Completa en `terraform/environments/dev/terraform.tfvars` (excluido en `.gitignore`):
- `owner_email`: correo del responsable.
- `cost_center`: código con formato `CC-XXXXXX`.
- `location`: ej. `"brazilsouth"` (con cuota disponible para Azure OpenAI `gpt-4.1-mini`).
- `image_tag = ""`: déjalo vacío en la primera aplicación para crear primero el Registry (`ACR`).

> **Seguridad:** nunca guardes API keys ni contraseñas en `*.tfvars`; usa Azure Key Vault + Identidad Administrada.

---

## 4. Despliegue en 2 fases

### Fase 1 — Infraestructura base y permisos RBAC

```bash
TF=terraform/environments/dev

terraform -chdir=$TF init -backend-config=../../backend.dev.hcl
terraform -chdir=$TF plan -var-file=terraform.tfvars
terraform -chdir=$TF apply -var-file=terraform.tfvars
terrform -chdir=terraform/environments/dev validate
```

Esto aprovisiona: **Resource Group**, **ADLS Gen2 (`raw`, `curated`, `output`)**, **Azure Container Registry**, **Key Vault**, **Azure OpenAI**, **User-Assigned Identity** con roles RBAC, **Log Analytics** y **Container App Environment**.

### Fase 2 — Subir imagen y activar el Agente en Container Apps *(opcional)*

El repositorio local no incluye `Dockerfile` por defecto. Si deseas publicar la UI de Streamlit en Container Apps:

1. Crea un `Dockerfile` en la raíz que instale dependencias con `uv` y ejecute `streamlit run src/agent/app.py --server.port=8501`.
2. Construye y publica la imagen en el ACR creado:
   ```bash
   ACR_NAME=$(terraform -chdir=$TF output -raw acr_login_server | cut -d. -f1)
   az acr build --registry "$ACR_NAME" --image cost-intelligence:v1 .
   ```
3. Cambia `image_tag = "v1"` en `terraform.tfvars` y ejecuta:
   ```bash
   terraform -chdir=$TF apply -var-file=terraform.tfvars
   terraform -chdir=$TF output -raw container_app_fqdn
   ```

---

## 5. Limpieza total para evitar costos o recursos fantasmas

Cuando finalices la demostración o evaluación, destruye todos los recursos del entorno:

```bash
terraform -chdir=terraform/environments/dev destroy -var-file=terraform.tfvars
```

Verifica en el Resource Group que no queden recursos activos:

```bash
az resource list --resource-group rg-cost-intelligence-dev --output table
```
