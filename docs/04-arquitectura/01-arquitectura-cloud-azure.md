# Arquitectura Cloud en Azure — Construction Cost Intelligence

Esta propuesta lleva la solución local a producción en Azure usando infraestructura como código ([`terraform/`](../../terraform/README.md)), con autenticación sin contraseñas mediante **Identidad Administrada (RBAC)** y escala bajo demanda para controlar costos.

---

## 1. Diagrama de arquitectura

```mermaid
flowchart LR
    A["Fuentes CSV<br/>(X, Y, Z, Histórico)"] --> B["Azure Data Lake Gen2<br/>(raw / curated / output)"]
    B --> C["Pipeline Analítico<br/>(analysis.py + forecast.py)"]
    C --> B
    ACR["Azure Container Registry<br/>(Imagen Docker)"] --> D["Azure Container Apps<br/>(Agente de IA :8501)"]
    B --> D
    KV["Azure Key Vault<br/>(Secretos con RBAC)"] -.-> D
    ID["User-Assigned Identity<br/>(AcrPull + RBAC)"] -.-> D
    AOAI["Azure OpenAI<br/>(gpt-4.1-mini)"] <--> D
    EXT["Búsqueda Externa<br/>(En pausa: insumos anónimos)"] -.-> D
    D --> LAW["Log Analytics<br/>(Logs y alertas)"]
    D --> U["Gerencia / Evaluador"]
```

---

## 2. Servicios de Azure y responsabilidad

| Componente | Servicio Azure (Terraform) | Para qué sirve |
|---|---|---|
| **Almacenamiento** | Azure Data Lake Storage Gen2 (`storage-account`) | Guarda los CSV originales (`raw/`), datos limpios (`curated/`) y resultados del modelo (`output/forecast.csv`, `modelo_coeficientes.json`). |
| **Registro de contenedores** | Azure Container Registry (`container-registry`) | Almacena la imagen Docker del proyecto (`cost-intelligence`). |
| **Cómputo y exposición** | Azure Container Apps (`container-apps`) | Sirve la interfaz web del Agente de IA (puerto `8501`, con `scale-to-zero` en desarrollo). El pipeline analítico se ejecuta por fuera y sus artefactos viajan en la imagen. |
| **Modelo de lenguaje** | Azure OpenAI (`azure-openai`) | Potencia el razonamiento y la conversación del agente (`gpt-4.1-mini`). |
| **Seguridad e identidad** | Key Vault + User-Assigned Identity | Gestiona secretos y permisos RBAC (`AcrPull`, `Key Vault Secrets User`, `Cognitive Services OpenAI User`, `Storage Blob Data Contributor`) sin credenciales en código. |
| **Monitoreo** | Log Analytics Workspace (`monitoring`) | Centraliza logs del contenedor y alertas ante fallos de despliegue. |

---

## 3. Diferencia entre IA convencional y Agente de IA

En esta solución conviven dos enfoques distintos que se complementan:

| Dimensión | IA convencional (Modelo predictivo) | Agente de IA (Asistente conversacional) |
|---|---|---|
| **Qué hace aquí** | Calcula pesos (`OLS`) y proyecta precios a 6 meses (`Regresión Lineal + ETS`). | Responde preguntas de negocio combinando resultados propios, explicaciones y contexto. |
| **Autonomía** | Ninguna: recibe una tabla y devuelve un cálculo fijo. | Decide por sí solo qué herramienta consultar según la pregunta del usuario. |
| **Uso de herramientas** | No llama sistemas externos. | Orquesta `consultar_forecast`, `consultar_hallazgos_eda`, `explicar_diferencia_ia` y `buscar_noticias_mercado`. |
| **Memoria** | Sin estado entre ejecuciones. | Conserva el hilo de la conversación (`InMemorySaver`) para responder repreguntas. |
| **Capacidad de acción** | Predice números. | Interpreta cifras, alerta incertidumbres (IC 95%) y señala límites reales (como la anonimización de `X, Y, Z`). |

---

## 4. Estimación mensual de costos en Azure (USD)

Estimación referencial usando la [Calculadora de precios de Azure](https://azure.microsoft.com/es-es/pricing/calculator/) (región `brazilsouth`):

| Servicio | Config. Dev / Demo | Costo Dev / mes | Config. Producción | Costo Prod / mes |
|---|---|---:|---|---:|
| **ADLS Gen2 (StorageV2)** | LRS, < 10 GB + pocas operaciones | ~\$0.50 | LRS/GRS, < 50 GB | ~\$2.00 |
| **Azure Container Registry** | SKU `Basic` | ~\$5.00 | SKU `Basic` / `Standard` | ~\$5.00 – \$20.00 |
| **Azure Container Apps** | Consumption (`min_replicas = 0`, uso bajo) | ~\$0.00 – \$5.00 | `min_replicas = 1` (0.5 vCPU, 1 GiB) | ~\$22.00 – \$35.00 |
| **Azure OpenAI (`gpt-4.1-mini`)** | GlobalStandard (uso puntual demo) | ~\$1.00 – \$3.00 | Uso continuo de gerencia | ~\$10.00 – \$30.00 |
| **Azure Key Vault** | Standard (pocos secretos/lecturas) | ~\$0.05 | Standard | ~\$0.10 |
| **Log Analytics** | `PerGB2018` (< 5 GB incluidos/bajo volumen) | ~\$0.00 – \$2.00 | Retención 30 días + alertas | ~\$5.00 – \$12.00 |
| **Total estimado mensual** | **Ambiente de prueba / demo** | **~\$7 – \$16 USD** | **Ambiente productivo** | **~\$44 – \$99 USD** |

> *Nota:* En `dev` el gasto se mantiene muy bajo porque Container Apps apaga réplicas cuando no hay uso (`min_replicas = 0`) y no desplegamos bases de datos relacionales innecesarias.
