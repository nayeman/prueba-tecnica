# Guía Paso a Paso — Despliegue en Azure con Terraform

Esta guía detalla cómo preparar, validar, desplegar y destruir de forma segura la infraestructura de **Construction Cost Intelligence** en Azure usando [`terraform/`](../../terraform/README.md), sin dejar recursos huérfanos ni secretos expuestos.

La app desplegada usa **Azure OpenAI (`gpt-4.1-mini`) con Identidad Administrada**: no requiere API keys dentro del contenedor.

---

## 1. Prerrequisitos

- Cuenta de **Azure** activa con permisos de creación de recursos y asignación de roles (`User Access Administrator` o `Owner`).
- **Azure CLI** (`az`) y **Terraform** (`>= 1.5.0`).
- **uv** para regenerar artefactos y el lockfile.
- Docker es **opcional**: la imagen se construye en ACR con `az acr build`.

```bash
az login
az account show
# Si tienes varias suscripciones:
az account set --subscription "<TU_SUBSCRIPTION_ID>"
```

---

## 2. Configurar el backend remoto (`.tfstate`)

El entorno `dev` ya usa `backend "azurerm" {}`. Crea el Storage Account de estado una sola vez (fuera del Resource Group de la app):

```bash
RG_TF=rg-tfstate
STATE_SA=sttfstate<tu_sufijo>

az group create --name "$RG_TF" --location brazilsouth
az storage account create \
  --name "$STATE_SA" \
  --resource-group "$RG_TF" \
  --location brazilsouth \
  --sku Standard_LRS \
  --kind StorageV2 \
  --min-tls-version TLS1_2 \
  --allow-blob-public-access false

USER_ID=$(az ad signed-in-user show --query id -o tsv)
STATE_ID=$(az storage account show --name "$STATE_SA" --resource-group "$RG_TF" --query id -o tsv)
az role assignment create --assignee "$USER_ID" --role "Storage Blob Data Contributor" --scope "$STATE_ID"

# La asignación de rol puede tardar unos minutos en propagarse.
az storage container create --name tfstate --account-name "$STATE_SA" --auth-mode login
```

Crea `terraform/backend.dev.hcl` (excluido de Git):

```hcl
resource_group_name  = "rg-tfstate"
storage_account_name = "sttfstate<tu_sufijo>"
container_name       = "tfstate"
key                  = "cost-intelligence-dev.tfstate"
use_azuread_auth     = true
```

Inicializa y migra el estado local si ya existía:

```bash
TF=terraform/environments/dev
terraform -chdir=$TF init -backend-config=../../backend.dev.hcl -migrate-state
```

> Si el estado remoto ya estaba creado, `terraform init` sin `-migrate-state` es suficiente.

---

## 3. Preparar variables locales (`terraform.tfvars`)

Copia la plantilla del entorno:

```bash
cp terraform/environments/dev/terraform.tfvars.example terraform/environments/dev/terraform.tfvars
```

Completa en `terraform/environments/dev/terraform.tfvars` (excluido en `.gitignore`):

- `owner_email`: correo del responsable.
- `cost_center`: código con formato `CC-XXXXXX`.
- `location`: `"brazilsouth"` (con cuota para Azure OpenAI `gpt-4.1-mini`).
- `image_tag = ""` en la primera aplicación (crea la infraestructura base sin Container App).
- `azure_openai_api_version = "2025-04-01-preview"` (soportada por `gpt-4.1-mini`).

> **Seguridad:** nunca guardes API keys ni contraseñas en `*.tfvars`; usa Azure Key Vault + Identidad Administrada.

---

## 4. Despliegue en 2 fases

### Fase 1 — Infraestructura base y permisos RBAC

```bash
TF=terraform/environments/dev

terraform -chdir=$TF fmt -check -recursive
terraform -chdir=$TF validate
terraform -chdir=$TF plan -var-file=terraform.tfvars
terraform -chdir=$TF apply -var-file=terraform.tfvars
```

Esto aprovisiona: **Resource Group**, **ADLS Gen2 (`raw`, `curated`, `output`)**, **Azure Container Registry**, **Key Vault**, **Azure OpenAI**, **User-Assigned Identity** con roles RBAC, **Log Analytics** y **Container App Environment**.

### Fase 2 — Imagen, pipeline y activación del Agente

1. Regenera los artefactos que viajan dentro de la imagen:

   ```bash
   uv lock --check
   uv run python -m src.pipeline.main
   ```

2. Construye y publica la imagen **liviana** en ACR (build remoto `linux/amd64`):

   ```bash
   ACR_NAME=$(terraform -chdir=$TF output -raw acr_login_server | cut -d. -f1)
   az acr build \
     --registry "$ACR_NAME" \
     --file docker/Dockerfile \
     --image cost-intelligence:v3 \
     --platform linux/amd64 .
   ```

3. Activa la Container App:

   ```bash
   # En terraform.tfvars: image_tag = "v3"
   terraform -chdir=$TF plan -var-file=terraform.tfvars
   terraform -chdir=$TF apply -var-file=terraform.tfvars
   ```

4. Obtén la URL pública:

   ```bash
   terraform -chdir=$TF output -raw container_app_fqdn
   ```

---

## 5. Verificación

```bash
FQDN=$(terraform -chdir=$TF output -raw container_app_fqdn)

# Health check del Agente
curl -f "https://$FQDN/health"

# Estado de la revisión
az containerapp revision list \
  --name ca-cost-agent-dev \
  --resource-group rg-cost-intelligence-dev -o table

# Logs del contenedor
az containerapp logs show \
  --name ca-cost-agent-dev \
  --resource-group rg-cost-intelligence-dev \
  --tail 100

# Variables inyectadas por Terraform
az containerapp show \
  --name ca-cost-agent-dev \
  --resource-group rg-cost-intelligence-dev \
  --query "properties.template.containers[0].env" -o table
```

Variables esperadas: `AZURE_CLIENT_ID`, `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_VERSION`, `AZURE_STORAGE_ACCOUNT` y `LLM_MODEL_ID=azure_openai:gpt-4.1-mini`.

En la UI valida:

- El indicador superior muestra **“Azure OpenAI · gpt-4.1-mini · Identidad administrada”** (también en `GET /config`).
- “Pronóstico 6 meses” devuelve los 6 meses con rangos 80% y 95%.
- “¿Qué insumos explican?” devuelve los hallazgos de `X`, `Y`, `Z`.
- “Noticias de insumos” devuelve el mensaje de pausa intencional.

---

## 6. Sobre la imagen

Objetivo: imagen pequeña y de arranque rápido para `scale-to-zero`.

| Decisión | Efecto |
|---|---|
| Build multi-stage (solo `.venv` + código en el stage final) | Sin `uv` ni cachés en la imagen final |
| `uv sync --frozen --no-default-groups --no-dev` | Instala solo el runtime del agente |
| Pipeline fuera del contenedor (grupo `analytics`) | Sin `statsmodels`, `scikit-learn`, `matplotlib`, `seaborn`, `pandas` ni `numpy` |
| UI web propia con Starlette en vez de Streamlit | Sin `pyarrow`, `pydeck`, `altair` ni `Pillow` |
| `langchain-openai` en vez de `langchain-azure-ai` | Menor superficie de dependencias para Azure OpenAI |

Resultado: **382 MB** (desde ~1.5 GB) y health check listo en **~3 s**.

Endpoints:

| Ruta | Uso |
|---|---|
| `GET /` | Página del chat |
| `GET /health` | Liveness y readiness de Container Apps |
| `GET /config` | Proveedor y modelo activos |
| `POST /chat` | `{"message": "...", "thread_id": "..."}` |

> La imagen de Azure es **Azure OpenAI only**. Para desarrollo local con Gemini, `uv sync` instala el grupo `gemini` y basta con `LLM_MODEL_ID=google_genai:gemini-2.5-flash` en `.env`.

---

## 7. Troubleshooting

| Síntoma | Causa probable | Acción |
|---|---|---|
| `ImagePullBackOff` | Identidad sin `AcrPull` o tag inexistente | Verificar rol y `az acr repository show-tags` |
| `401`/`403` contra Azure OpenAI | Falta `Cognitive Services OpenAI User` o `AZURE_CLIENT_ID` incorrecto | Revisar RBAC y variable de entorno |
| `400`/`404` del modelo | `AZURE_OPENAI_API_VERSION` incompatible | Probar `2025-04-01-preview` o una versión posterior |
| La revisión se reinicia | El proceso tarda más que el probe | Subir `initial_delay` del liveness o `min_replicas=1` |
| `FileNotFoundError` de `output/` | `.dockerignore` excluyó artefactos | Verificar `COPY output/` y reconstruir |
| Cold start lento | `min_replicas=0` | Para la demo: `min_replicas=1` |

---

## 8. Limpieza total para evitar costos o recursos fantasmas

```bash
terraform -chdir=terraform/environments/dev destroy -var-file=terraform.tfvars
```

Verifica que no queden recursos activos:

```bash
az resource list --resource-group rg-cost-intelligence-dev --output table
```

El `rg-tfstate` se elimina **solo** cuando ya no haya entornos que dependan de él:

```bash
az group delete --name rg-tfstate --yes --no-wait
```
