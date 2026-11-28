# Consultoría 1 — Gestión de Costos Operativos en Construcción

Solución end-to-end para explicar qué materias primas (`X`, `Y`, `Z`) determinan el costo de dos equipos críticos (`Equipo 1` y `Equipo 2`), proyectar sus precios a **6 meses** con intervalos de predicción, consultar hallazgos mediante un **Agente de IA** y provisionar la infraestructura propuesta en **Azure** con Terraform.

---

## Hallazgos y resultados principales

- **Equipo 1:** explicado en `~20%` por `X` y `~80%` por `Y` (`R²_adj = 0.9947`); `Z` es ruido (`p = 0.999`) y se descarta.
- **Equipo 2:** explicado en proporciones similares (`~33%` cada una) por `X`, `Y` y `Z` (`R²_adj = 0.9915`).
- **Backtesting mensual (12 meses):** la **Regresión Lineal** superó a Random Forest y SARIMAX sin sobreajuste (`MAPE Test = 0.32%` en Equipo 1 y `0.14%` en Equipo 2).
- **Proyección a 6 meses (`2023-09` a `2024-02`):** primero se proyectan `X, Y, Z` con Suavizamiento Exponencial amortiguado (sin fuga de datos) y se propaga su incertidumbre al `80%` y `95%` en [`output/forecast.csv`](output/forecast.csv).

---

## Entregables del proyecto

| # | Entregable | Ubicación | Cómo verlo o ejecutarlo |
|---|---|---|---|
| 1 | Notebooks paso a paso (EDA, Selección, Modelos) | [`notebooks/`](notebooks/) | Abrir `01`, `02` y `03` en Jupyter / VS Code |
| 2 | Pipeline reproducible (`assets/` + `output/`) | [`src/pipeline/`](src/pipeline/) | `uv run python -m src.pipeline.main` |
| 3 | Agente de IA (LangChain + UI web) | [`src/agent/`](src/agent/) | `uv run python -m uvicorn src.agent.app:app --port 8501` |
| 4 | Arquitectura Azure, costos e IA vs. Agente + Guía despliegue | [`docs/04-arquitectura/01-arquitectura-cloud-azure.md`](docs/04-arquitectura/01-arquitectura-cloud-azure.md), [`docs/02-guias/01-despliegue-azure-terraform.md`](docs/02-guias/01-despliegue-azure-terraform.md) y [`terraform/`](terraform/README.md) | `terraform -chdir=terraform/environments/dev validate` |
| 5 | Informe final con visualizaciones | [`docs/03-informes/01-informe-final.md`](docs/03-informes/01-informe-final.md) | Lectura directa |

---

## Ejecución rápida local

Requisitos: Python `>= 3.13`, `uv` y una API key de Gemini ([aistudio.google.com](https://aistudio.google.com)).

```bash
# 1. Instalar dependencias
uv sync

# 2. Configurar variables de entorno (agregar GOOGLE_API_KEY en .env)
cp .env.example .env

# 3. Correr pipeline completo (genera output/ y assets/)
uv run python -m src.pipeline.main

# 4. Levantar Agente de IA en http://localhost:8501
uv run python -m uvicorn src.agent.app:app --port 8501
```

> **Despliegue en Azure:** la app se publica en Container Apps con Azure OpenAI (`gpt-4.1-mini`) e Identidad Administrada, sin API keys en el contenedor. Pasos completos en [`docs/02-guias/01-despliegue-azure-terraform.md`](docs/02-guias/01-despliegue-azure-terraform.md).

> **Nota sobre búsqueda externa en el Agente:** La tool `buscar_noticias_mercado` está registrada y lista, pero en pausa intencional porque en los datos del caso las materias primas (`X, Y, Z`) y equipos (`1, 2`) están anonimizados.

---

## Estructura del repositorio

```text
├── AGENTS.md                      # Contexto y reglas del proyecto para agentes
├── PLAN.md                        # Hoja de ruta detallada de ejecución
├── data/                          # Fuentes CSV (X, Y, Z, historico_equipos)
├── notebooks/
│   ├── 01-analisis-exploratorio-eda.ipynb
│   ├── 02-seleccion-variables.ipynb
│   └── 03-modelos-predictivos.ipynb
├── assets/                        # Gráficas PNG usadas en el informe final
├── output/                        # forecast.csv, metricas_backtest.json, modelo_coeficientes.json
├── src/
│   ├── config/                    # settings.py (.env) y logger.py
│   ├── pipeline/                  # analysis.py, forecast.py y main.py
│   ├── agent/                     # tools.py, agent.py y app.py (API + servidor UI)
│   └── ui/                        # Interfaz web modular (index.html, styles.css, app.js)
├── docker/                        # Dockerfile multi-stage del Agente
├── docs/
│   ├── 01-caso/                   # Enunciado original
│   ├── 02-guias/                  # Guía de despliegue en Azure
│   ├── 03-informes/               # 01-informe-final.md (7 secciones + gráficas)
│   └── 04-arquitectura/           # 01-arquitectura-cloud-azure.md + estimación mensual
└── terraform/                     # IaC modular Azure (dev, stg, prod)
```
