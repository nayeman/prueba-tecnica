# Arquitectura Cloud y ML vs. Agente de IA

## 1. Arquitectura propuesta en la nube (Azure)

```mermaid
flowchart LR
    A["Fuentes externas<br/>CSVs / APIs"] --> B["Ingesta y Almacenamiento<br/>Azure Data Factory +<br/>ADLS Gen2 (Raw / Curated)"]
    B --> C["Procesamiento Analítico<br/>Azure Functions / Databricks<br/>(Limpieza Y.csv / Z.csv)"]
    C --> D["Ejecución del Modelo<br/>Azure Machine Learning<br/>(OLS + SARIMAX)"]
    D --> E["Artefactos<br/>Azure Blob / ML Registry<br/>(modelo + forecast.csv)"]
    E --> F["Exposición y Agente<br/>Azure Container Apps<br/>(Streamlit + LangChain)"]
    KV["Azure Key Vault<br/>(API Keys / Secretos)"] -.-> F
    AOAI["Azure OpenAI Service<br/>(LLM)"] <--> F
    F --> G["Usuario / Gerencia"]
```

**Servicios de Azure utilizados:**
- **Azure Data Factory + ADLS Gen2:** Orquestación de ingesta y almacenamiento en capas *Raw* / *Curated*.
- **Azure Functions / Databricks:** Limpieza y estandarización de formatos (`Y.csv`, `Z.csv`).
- **Azure Machine Learning:** Ejecución programada de `analysis.py` (OLS) y `forecast.py` (`SARIMAX`).
- **Azure Container Apps + Azure OpenAI + Key Vault:** Despliegue del Agente LangChain + Streamlit con secretos gestionados.

---

## 2. ML / IA Convencional vs. Agente de IA

```mermaid
flowchart TB
    subgraph ML["ML / IA Convencional (Pasivo — 1 paso)"]
        direction LR
        D1["Datos (X, Y, Z)"] --> M1["OLS / SARIMAX<br/>(calcula y termina)"] --> S1["Pronóstico numérico"]
    end

    subgraph AG["Agente de IA (Autónomo — Ciclo)"]
        direction LR
        U["Pregunta"] --> LLM["LLM (Decide qué hacer)"]
        LLM <--> MEM["Memoria (thread_id)"]
        LLM <--> T1["Tool: forecast.csv"]
        LLM <--> T2["Tool: modelo OLS"]
        LLM <--> T3["Tool: noticias web"]
        LLM --> OUT["Respuesta + contexto"]
    end
```

| Concepto | ML / IA Convencional (`src/pipeline/`) | Agente de IA (`src/agent/`) |
|---|---|---|
| **Autonomía** | Nula: ejecuta un cálculo fijo cuando se invoca. | Alta: planifica qué pasos seguir según la pregunta. |
| **Herramientas** | No usa: solo procesa su entrada directa. | Consulta `forecast.csv`, coeficientes OLS y búsqueda web. |
| **Memoria** | Sin estado entre ejecuciones. | Mantiene contexto multi-turno (`InMemorySaver`). |
| **Capacidad de acción** | Entrega una predicción numérica o clasificación. | Cruza datos del modelo con contexto externo y responde. |
