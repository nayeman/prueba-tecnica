# Consultoría 1 — Gestión de Costos Operativos

Analizamos el histórico de precios de dos equipos de construcción (`Equipo 1` y `Equipo 2`) frente a tres materias primas (`X`, `Y`, `Z`) para identificar qué insumos determinan cada costo, descartar el ruido, proyectar precios a 6 meses con intervalos de confianza y exponer los hallazgos mediante un Agente de IA.

---

## Qué hicimos (resumen directo)

1. **Limpieza y análisis** ([`analysis.py`](src/pipeline/analysis.py) y [`01-analisis-exploratorio-eda.ipynb`](notebooks/01-analisis-exploratorio-eda.ipynb)): Estandarizamos las fuentes (`Y.csv` con BOM, `;` y coma decimal; `Z.csv` con columnas invertidas) y corrimos regresiones OLS sobre `historico_equipos.csv` (2010–2023).
   - **Equipo 1:** explicado en ~80 % por **Y** y ~20 % por **X** (`R² = 0.9947`); **Z** no aporta señal ($p = 0.9989$) y se descarta.
   - **Equipo 2:** explicado en proporciones similares (~33 % cada una) por **X, Y y Z** (`R² = 0.9915`).
2. **Proyección a 6 meses** ([`forecast.py`](src/pipeline/forecast.py)): Proyectamos cada materia prima con `SARIMAX(1,1,1)` y propagamos los intervalos de confianza (80 % y 95 %) hacia ambos equipos en `output/forecast.csv`.
3. **Agente de IA** ([`src/agent/`](src/agent/)): Asistente conversacional con LangChain (`create_agent`) + Streamlit que consulta el forecast, los coeficientes OLS y noticias recientes del mercado.
4. **Arquitectura Azure e informe** ([`docs/`](docs/)): Diseño propuesto en Azure, diferencia entre ML tradicional vs. Agente de IA e informe ejecutivo completo.

---

## Entregables del caso

| # | Entregable | Ubicación | Cómo verlo o ejecutarlo |
|---|---|---|---|
| 1 | Código funcional (EDA + OLS) | [`notebooks/01-analisis-exploratorio-eda.ipynb`](notebooks/01-analisis-exploratorio-eda.ipynb), [`src/pipeline/analysis.py`](src/pipeline/analysis.py) | `uv run python -m src.pipeline.analysis` |
| 2 | Proyección de costos (SARIMAX) | [`src/pipeline/forecast.py`](src/pipeline/forecast.py) | `uv run python -m src.pipeline.forecast` |
| 3 | Agente de IA (LangChain + Streamlit) | [`src/agent/`](src/agent/) | `uv run streamlit run src/agent/app.py` |
| 4 | Arquitectura cloud (Azure) | [`docs/04-arquitectura/01-arquitectura-cloud-azure.md`](docs/04-arquitectura/01-arquitectura-cloud-azure.md) | Lectura directa (Mermaid) |
| 5 | Informe final | [`docs/03-informes/01-informe-final.md`](docs/03-informes/01-informe-final.md) | Lectura directa (7 secciones) |
| 6 | Caso original (PDF) | [`docs/01-caso/`](docs/01-caso/) | Abrir el PDF |

---

## Paso a paso para ejecutar

**Requisitos:** Python ≥ 3.12, `uv` y una API key de Gemini ([aistudio.google.com](https://aistudio.google.com)).

```bash
# 1. Instalar dependencias
uv sync

# 2. Configurar variables de entorno (coloca tu GOOGLE_API_KEY en .env)
cp .env.example .env

# 3. Ejecutar el análisis completo y generar gráficas + forecast en output/
uv run python -m src.pipeline.main

# 4. Levantar el Agente de IA en http://localhost:8501
uv run streamlit run src/agent/app.py
```

Para revisar el análisis exploratorio paso a paso con todas las gráficas ya ejecutadas, abre [`notebooks/01-analisis-exploratorio-eda.ipynb`](notebooks/01-analisis-exploratorio-eda.ipynb).

---

## Estructura del proyecto

```text
├── data/                          # Datos fuente
│   ├── X.csv                      # Materia prima X
│   ├── Y.csv                      # Materia prima Y (BOM UTF-8, sep=';', decimal=',')
│   ├── Z.csv                      # Materia prima Z (columnas invertidas)
│   └── historico_equipos.csv      # Histórico de precios de equipos (2010-2023)
│
├── docs/                          # Documentación del proyecto
│   ├── 01-caso/                   # Enunciado original de la prueba (PDF)
│   ├── 02-guias/                  # Guías de uso y referencia
│   ├── 03-informes/               # Informes de análisis y resultados
│   │   └── 01-informe-final.md    # Informe ejecutivo completo
│   └── 04-arquitectura/           # Diseño de arquitectura cloud
│       └── 01-arquitectura-cloud-azure.md
│
├── notebooks/                     # Jupyter notebooks
│   └── 01-analisis-exploratorio-eda.ipynb
│
├── src/                           # Código fuente
│   ├── config/                    # settings.py (.env) + logger.py
│   ├── pipeline/                  # main.py + analysis.py (EDA/OLS) + forecast.py (SARIMAX)
│   └── agent/                     # tools.py + agent.py (LangChain) + app.py (Streamlit)
│
├── output/                        # Gráficas PNG/HTML, modelo_coeficientes.json, forecast.csv
└── terraform/                     # Infraestructura como código (Azure)
```

---

## Documentación completa

| Documento | Descripción |
|---|---|
| [`docs/01-caso/`](docs/01-caso/) | PDF con el enunciado original de la consultoría |
| [`docs/03-informes/01-informe-final.md`](docs/03-informes/01-informe-final.md) | Explicación del caso, supuestos, resultados OLS, proyecciones y mejoras futuras |
| [`docs/04-arquitectura/01-arquitectura-cloud-azure.md`](docs/04-arquitectura/01-arquitectura-cloud-azure.md) | Arquitectura Azure propuesta + comparación ML convencional vs. Agente de IA |
