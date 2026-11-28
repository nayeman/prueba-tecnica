# Arquitectura Cloud en Azure — Construction Cost Intelligence

Esta arquitectura lleva la solución a Azure usando Terraform ([`terraform/`](../../terraform/README.md)), sin contraseñas en código (**Identidad Administrada + RBAC**) y con escala a cero en desarrollo para mantener el costo al mínimo.

---

## 1. Flujo completo paso a paso

```mermaid
flowchart LR
    subgraph P1["1. Datos y Modelo (Batch)"]
        A["CSVs históricos<br/>(X, Y, Z, Equipos)"] --> B["ADLS Gen2<br/>(raw / curated / output)"]
        B --> C["Pipeline Python<br/>(analysis.py + forecast.py)"]
        C --> B
    end

    subgraph P2["2. Despliegue y Seguridad"]
        ACR["Container Registry<br/>(Imagen Docker)"] --> D["Container Apps<br/>(App + Agente :8501)"]
        ID["Identidad Administrada<br/>(RBAC sin contraseñas)"] -.-> D
        KV["Key Vault<br/>(Secretos)"] -.-> D
    end

    subgraph P3["3. Conversación e IA"]
        U["Gerencia / Evaluador"] <--> D
        D <--> AOAI["Azure OpenAI<br/>(gpt-4.1-mini)"]
        D -.-> EXT["Búsqueda Externa<br/>(En pausa: X, Y, Z anónimos)"]
        D --> LAW["Log Analytics<br/>(Logs y alertas)"]
    end
```

### ¿Qué pasa en cada paso?

1. **Ingesta y almacenamiento:** Los archivos originales (`X.csv`, `Y.csv`, `Z.csv`, `historico_equipos.csv`) entran a **Azure Data Lake Storage Gen2** (`raw/`).
2. **Cálculo del modelo (IA convencional):** El pipeline en Python limpia las series, valida variables (`OLS`) y genera la proyección a 6 meses (`output/forecast.csv` y `modelo_coeficientes.json`). Estos resultados viajan empaquetados en la imagen Docker del servicio.
3. **Publicación y seguridad sin claves:** La imagen se guarda en **Azure Container Registry (ACR)** y se ejecuta en **Azure Container Apps** (puerto `8501`). Una **Identidad Administrada (RBAC)** le da permiso automático para descargar la imagen, leer secretos en **Key Vault** y llamar a **Azure OpenAI**, sin guardar API keys en el código.
4. **Atención al usuario (Agente de IA):** Cuando alguien pregunta en el chat web, **Container Apps** envía la pregunta a **Azure OpenAI (`gpt-4.1-mini`)**, el agente decide qué herramienta consultar (`consultar_forecast`, `consultar_hallazgos_eda` o `buscar_noticias_mercado`) y responde con cifras reales del modelo. Todo queda registrado en **Log Analytics**.

---

## 2. Servicios de Azure y por qué los elegimos

| Paso | Servicio Azure (módulo Terraform) | Qué resuelve |
|---|---|---|
| **Almacenamiento** | ADLS Gen2 (`storage-account`) | Guarda datos crudos (`raw/`), curados (`curated/`) y artefactos (`output/`). Sin necesidad de pagar una base de datos relacional. |
| **Empaquetado** | Container Registry (`container-registry`) | Almacena la imagen Docker de la aplicación (`cost-intelligence`). |
| **Ejecución web** | Container Apps (`container-apps`) | Expone la UI y API del agente (`:8501`). En `dev` baja a `0` réplicas si nadie lo usa (`scale-to-zero`). |
| **Cerebro LLM** | Azure OpenAI (`azure-openai`) | Modelo `gpt-4.1-mini` para interpretar preguntas, elegir herramientas y redactar respuestas. |
| **Seguridad** | Key Vault + User-Assigned Identity | Gestiona acceso por roles RBAC (`AcrPull`, `Key Vault Secrets User`, `Cognitive Services OpenAI User`, `Storage Blob Data Contributor`). |
| **Observabilidad** | Log Analytics (`monitoring`) | Centraliza logs del contenedor y alertas ante fallos. |

> **¿Por qué el agente corre en Container Apps y no en Azure AI Foundry Agent Service?**  
> Porque así el mismo código funciona **100% local (con Gemini)** y **en Azure (con Azure OpenAI)** cambiando solo una variable de entorno, y las herramientas leen `forecast.csv` en milisegundos sin saltos extra de red. Si en una segunda fase la empresa necesita conectar el agente a Teams, hacer RAG sobre contratos PDF o activar *Bing Grounding* administrado, la evolución natural es mover la orquestación a **Azure AI Foundry Agent Service**.

---

## 3. IA convencional vs. Agente de IA (cómo se complementan aquí)

| Dimensión | IA convencional (Modelo predictivo) | Agente de IA (Asistente conversacional) |
|---|---|---|
| **Rol en el proyecto** | Calcula pesos (`OLS`) y proyecta precios a 6 meses (`Regresión Lineal + ETS`). | Traduce esos números a decisiones de negocio en lenguaje natural. |
| **Autonomía** | Nula: recibe una tabla y devuelve siempre el mismo cálculo. | Decide por sí solo qué herramienta usar según lo que pregunte el usuario. |
| **Uso de herramientas** | No interactúa con sistemas externos. | Orquesta `consultar_forecast`, `consultar_hallazgos_eda` y `buscar_noticias_mercado`. |
| **Memoria** | Sin memoria entre ejecuciones. | Recuerda la conversación actual (`InMemorySaver`) para responder repreguntas. |
| **Capacidad de acción** | Entrega pronósticos numéricos. | Compara escenarios, explica riesgos (`IC 80% / IP 95%`) y aclara límites reales (como la anonimización de `X, Y, Z`). |

---

## 4. Costo mensual estimado en Azure (USD)

Referencia calculada con la [Calculadora de precios de Azure](https://azure.microsoft.com/es-es/pricing/calculator/) en región `brazilsouth`:

| Servicio | Dev / Demo | Costo Dev / mes | Producción | Costo Prod / mes |
|---|---|---:|---|---:|
| **ADLS Gen2 (StorageV2)** | LRS, < 10 GB | ~\$0.50 | LRS/GRS, < 50 GB | ~\$2.00 |
| **Container Registry** | SKU `Basic` | ~\$5.00 | SKU `Basic` / `Standard` | ~\$5.00 – \$20.00 |
| **Container Apps** | Consumption (`min_replicas = 0`) | ~\$0.00 – \$5.00 | `min_replicas = 1` (0.5 vCPU, 1 GiB) | ~\$22.00 – \$35.00 |
| **Azure OpenAI (`gpt-4.1-mini`)** | Uso puntual demo | ~\$1.00 – \$3.00 | Uso continuo de gerencia | ~\$10.00 – \$30.00 |
| **Key Vault** | Standard | ~\$0.05 | Standard | ~\$0.10 |
| **Log Analytics** | `PerGB2018` (< 5 GB) | ~\$0.00 – \$2.00 | Retención 30 días + alertas | ~\$5.00 – \$12.00 |
| **Total estimado** | **Ambiente de prueba** | **~\$7 – \$16 USD** | **Ambiente productivo** | **~\$44 – \$99 USD** |

> Para desplegar esta infraestructura paso a paso, revisa [`docs/02-guias/01-despliegue-azure-terraform.md`](../02-guias/01-despliegue-azure-terraform.md).
