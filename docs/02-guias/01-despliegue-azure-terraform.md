# Guía Paso a Paso — Despliegue en Azure con Terraform

Despliegue completo de **Construction Cost Intelligence** en Azure usando [`terraform/`](../../terraform/README.md). La app se autentica con **Identidad Administrada (RBAC)** hacia Azure OpenAI (`gpt-4.1-mini`), sin API keys en el contenedor.

**Resumen del flujo (5 pasos):**
1. Iniciar sesión en Azure (`az login`).
2. Preparar el backend remoto para guardar el `.tfstate` *(solo la primera vez)*.
3. Crear `terraform.tfvars` y desplegar la infraestructura base (`image_tag = ""`).
4. Generar los resultados del modelo, construir la imagen Docker en ACR y activar la app (`image_tag = "v3"`).
5. Probar la URL pública y, si ya terminaste la demo, destruir recursos para no generar costos.

> **¿Por qué se despliega en 2 fases?** Porque **Container Apps** necesita que la imagen ya exista en **ACR** antes de arrancar. Por eso primero creamos ACR e infraestructura base (`image_tag = ""`), subimos la imagen y luego encendemos la app (`image_tag = "v3"`).

---

## Paso 1 — Prerrequisitos y sesión en Azure

Necesitas **Azure CLI** (`az`), **Terraform** (`>= 1.5.0`), **uv** y permisos `Owner` o `User Access Administrator`. Docker local es **opcional** (la imagen se compila directo en Azure con `az acr build`).

```bash
az login
az account set --subscription "<TU_SUBSCRIPTION_ID>"
```

---

## Paso 2 — Configurar el estado remoto de Terraform *(solo la primera vez)*

El entorno `dev` guarda su estado en Azure Storage (`backend "azurerm" {}`). Crea el contenedor de estado una sola vez:

```bash
RG_TF=rg-tfstate
STATE_SA=sttfstate<tu_sufijo>   # Debe ser único globalmente, solo minúsculas y números

az group create --name "$RG_TF" --location brazilsouth
az storage account create \
  --name "$STATE_SA" \
  --resource-group "$RG_TF" \
  --location brazilsouth \
  --sku Standard_LRS \
  --kind StorageV2 \
  --min-tls-version TLS1_2 \
  --allow-blob-public-access false

# Darte permiso de escritura sobre el estado (puede tardar 1-2 min en propagarse)
USER_ID=$(az ad signed-in-user show --query id -o tsv)
STATE_ID=$(az storage account show --name "$STATE_SA" --resource-group "$RG_TF" --query id -o tsv)
az role assignment create --assignee "$USER_ID" --role "Storage Blob Data Contributor" --scope "$STATE_ID"

az storage container create --name tfstate --account-name "$STATE_SA" --auth-mode login
```

Crea `terraform/backend.dev.hcl` (ignorado en Git):

```hcl
resource_group_name  = "rg-tfstate"
storage_account_name = "sttfstate<tu_sufijo>"
container_name       = "tfstate"
key                  = "cost-intelligence-dev.tfstate"
use_azuread_auth     = true
```

Inicializa Terraform conectándolo a ese estado:

```bash
TF=terraform/environments/dev
terraform -chdir=$TF init -backend-config=../../backend.dev.hcl -migrate-state
```

---

## Paso 3 — Configurar variables (`terraform.tfvars`)

```bash
cp terraform/environments/dev/terraform.tfvars.example terraform/environments/dev/terraform.tfvars
```

Edita `terraform/environments/dev/terraform.tfvars` (excluido en `.gitignore`):
- `owner_email`: tu correo.
- `cost_center`: formato `CC-XXXXXX`.
- `location`: `"brazilsouth"` (región con cuota para `gpt-4.1-mini`).
- `image_tag = ""`: déjalo vacío en la primera corrida.
- `azure_openai_api_version = "2025-04-01-preview"`.

> Nunca guardes contraseñas ni API keys en `*.tfvars`.

---

## Paso 4 — Desplegar infraestructura, imagen y Agente

### 4A. Crear infraestructura base y permisos RBAC

```bash
TF=terraform/environments/dev
terraform -chdir=$TF fmt -check -recursive
terraform -chdir=$TF validate
terraform -chdir=$TF apply -var-file=terraform.tfvars
```

Esto crea: **Resource Group**, **ADLS Gen2**, **ACR**, **Key Vault**, **Azure OpenAI**, **Identidad Administrada (RBAC)**, **Log Analytics** y el **Container App Environment**.

### 4B. Generar resultados del modelo y subir la imagen a ACR

```bash
# 1. Generar output/ (forecast.csv, modelo_coeficientes.json, metricas_backtest.json)
uv lock --check
uv run python -m src.pipeline.main

# 2. Construir imagen liviana directo en Azure (linux/amd64)
ACR_NAME=$(terraform -chdir=$TF output -raw acr_login_server | cut -d. -f1)
az acr build \
  --registry "$ACR_NAME" \
  --file docker/Dockerfile \
  --image cost-intelligence:v3 \
  --platform linux/amd64 .
```

### 4C. Encender la Container App y obtener la URL

Cambia `image_tag = "v3"` en `terraform/environments/dev/terraform.tfvars` y aplica de nuevo:

```bash
terraform -chdir=$TF apply -var-file=terraform.tfvars
terraform -chdir=$TF output -raw container_app_fqdn
```

---

## Paso 5 — Verificar que todo funcione

```bash
FQDN=$(terraform -chdir=$TF output -raw container_app_fqdn)

# 1. Health check (debe responder {"status":"ok"})
curl -f "https://$FQDN/health"

# 2. Ver configuración activa del modelo
curl -s "https://$FQDN/config"

# 3. Ver logs en caso de error
az containerapp logs show \
  --name ca-cost-agent-dev \
  --resource-group rg-cost-intelligence-dev \
  --tail 100
```

En el navegador (`https://$FQDN`), valida 4 cosas rápidas:
1. Arriba aparece **“Azure OpenAI · gpt-4.1-mini · Identidad administrada”**.
2. Preguntar por **“Pronóstico 6 meses”** muestra los 6 meses con rangos 80% y 95%.
3. Preguntar **“¿Qué insumos explican?”** muestra los pesos reales de `X`, `Y`, `Z`.
4. Preguntar por **“Noticias de insumos”** aclara que la búsqueda está en pausa por anonimización.

---

## Cómo se optimizó la imagen Docker (382 MB, ~3 s de arranque)

| Decisión | Para qué |
|---|---|
| Build multi-stage | Deja solo `.venv` y el código necesario, sin `uv` ni cachés |
| `uv sync --frozen --no-default-groups --no-dev` | Excluye librerías pesadas de análisis (`pandas`, `scikit-learn`, `statsmodels`, `matplotlib`) |
| UI propia con **Starlette + HTML** | Evita el peso de Streamlit (`pyarrow`, `altair`, `Pillow`) |
| `langchain-openai` directo | Menos dependencias que `langchain-azure-ai` |

Rutas expuestas por la app: `GET /` (chat), `GET /health`, `GET /config` y `POST /chat`.

> Para correr **localmente con Gemini**, usa `uv sync` y configura `LLM_MODEL_ID=google_genai:gemini-2.5-flash` en `.env`.

---

## Problemas frecuentes (Troubleshooting)

| Síntoma | Causa probable | Solución |
|---|---|---|
| `ImagePullBackOff` | Falta permiso `AcrPull` o el tag no existe | Revisar rol RBAC y `az acr repository show-tags -n $ACR_NAME --repository cost-intelligence` |
| `401` / `403` en Azure OpenAI | Falta rol `Cognitive Services OpenAI User` o `AZURE_CLIENT_ID` | Revisar asignación RBAC de la Identidad Administrada |
| `400` / `404` del modelo | Versión de API incompatible | Usar `2025-04-01-preview` o posterior |
| La revisión se reinicia | Arranque lento para el probe | Subir `initial_delay` o poner `min_replicas = 1` |
| `FileNotFoundError` en `output/` | Faltó correr `src.pipeline.main` antes de `az acr build` | Ejecutar el pipeline y reconstruir la imagen |

---

## Limpieza total (evitar costos al terminar)

```bash
terraform -chdir=terraform/environments/dev destroy -var-file=terraform.tfvars

# Confirmar que el Resource Group quedó vacío
az resource list --resource-group rg-cost-intelligence-dev --output table
```

Solo si ya no usarás ningún entorno en Azure, elimina también el almacenamiento del estado:

```bash
az group delete --name rg-tfstate --yes --no-wait
```
