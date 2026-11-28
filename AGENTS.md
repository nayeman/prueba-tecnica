# AGENTS.md — Contexto del Proyecto

> Guía operativa para cualquier agente o colaborador que trabaje en este repositorio (**Prueba Técnica Senior — Gestión de Costos Operativos en Proyectos de Construcción**).

---

## 1. Propósito del proyecto
Resolver de principio a fin el caso de consultoría ([`docs/01-caso/Caso consultoria 1 - candidato.md`](docs/01-caso/Caso%20consultoria%201%20-%20candidato.md)): una constructora necesita entender qué materias primas (`X`, `Y`, `Z`) explican el precio de dos equipos críticos (`Equipo 1` y `Equipo 2`), proyectar sus costos a **6 meses** con intervalos de predicción, exponer los resultados mediante un **Agente de IA** con contexto de mercado, diseñar la **arquitectura cloud en Azure** (con IaC en Terraform) y entregar un **informe ejecutivo**.

---

## 2. Reglas de trabajo y estilo (obligatorias)

1. **Consultar siempre antes de decidir:** Ante cualquier decisión de diseño, negocio o alcance (ej. cómo maneja el agente que los materiales `X, Y, Z` son anónimos, qué servicios incluir en Terraform o qué modelo usar en producción), **pregunta al usuario antes de implementar**.
2. **Usar las skills del repositorio (`.agents/skills/`):**
   - `py-review`: nombres descriptivos, funciones limpias, sin silenciar errores, type hints y docstrings en código Python (`src/`).
   - `ponytail-dev`: solución más simple y directa que funcione, cero sobreingeniería o abstracciones innecesarias.
   - `terraform-scaffold`: seguir obligatoriamente `EST-TF-001` (estructura modular `base/` → `composition/` → `environments/`) y `EST-TF-002` (etiquetado `tags.tf`, validaciones y `terraform fmt -check`).
   - `commit`: commits lógicos atómicos con Conventional Commits + gitmoji.
3. **Tono humano, claro y sin rodeos:**
   - Redactar notebooks, comentarios e informes como los escribiría un consultor explicando a negocio: directo, amigable y sin redundancias.
   - Ejemplo de estilo esperado: *"Medir qué tanto se mueven juntos los precios el mismo día y cuántos días tarda en reflejarse en el equipo un cambio de la materia prima (`lag`)."*
   - En notebooks: subtítulo → mensaje corto de qué hace el bloque → código simple sin funciones innecesarias → observaciones en viñetas cortas.
4. **Organización limpia de archivos y visuales:**
   - Código fuente modular y simple en `src/` (`config/`, `pipeline/`, `agent/`).
   - Gráficos exportados para informes/README en `assets/` (no mezclados con datos crudos).
   - Artefactos generados por el pipeline (`modelo_coeficientes.json`, `forecast.csv`) en `output/`.
   - Nunca versionar secretos (`.env`, `*.tfvars`, `*.tfstate`).

---

## 3. Datos y hallazgos reales verificados (no inventar cifras)

- **Fuentes en `data/`:** `X.csv`, `Y.csv` (BOM UTF-8, `;`, coma decimal, `D/M/YYYY`), `Z.csv` (columnas invertidas `Price, Date`) y `historico_equipos.csv` (consolidado principal).
- **Cobertura consolidada:** `2010-01-04` a `2023-08-31` (`3,530` registros diarios en días hábiles, `0` nulos).
- **Volatilidad y outliers (`1.5 × IQR`):** `Price_X` tiene el mayor CV (`32.25%`) y `0` outliers; `Price_Y` (`8.24%`) y `Price_Equipo1` (`6.32%`) concentran outliers superiores por el alza 2021–2023.
- **Dinámica temporal:** Correlación máxima sobre retornos diarios en `lag = 0` días (transmisión contemporánea).
- **Validación estadística (`02-seleccion-variables.ipynb`):**
  - `VIF < 5` en las tres materias primas (`X = 1.34`, `Y = 3.61`, `Z = 3.54`).
  - Cointegración Engle-Granger significativa con `Y` y `Z` (`p < 0.02`).
  - **Equipo 1:** `Price_Equipo1 ≈ -0.08 + 0.20·Price_X + 0.80·Price_Y` (`R²_adj = 0.9947`); `Price_Z` es ruido (`p = 0.999`).
  - **Equipo 2:** `Price_Equipo2 ≈ 1.23 + 0.33·Price_X + 0.34·Price_Y + 0.33·Price_Z` (`R²_adj = 0.9915`).
- **Modelado y backtesting mensual (`03-modelos-predictivos.ipynb`):**
  - Serie mensual (`164` meses: `152` train, `12` test).
  - **Regresión Lineal** supera a Random Forest y empata/supera levemente a SARIMAX sin sobreajuste:
    - Equipo 1: `MAPE Train = 0.30%`, `MAPE Test = 0.32%` (`MAE = 1.54`).
    - Equipo 2: `MAPE Train = 0.25%`, `MAPE Test = 0.14%` (`MAE = 1.38`).
  - Pronóstico a 6 meses (`2023-09` a `2024-02`, proyectando primero `X, Y, Z` con `ExponentialSmoothing` amortiguado para evitar fuga de datos) con IP 95%:
    - Equipo 1: `461.60 [409.29, 513.91]` (mes 1) → `460.39 [332.50, 588.29]` (mes 6).
    - Equipo 2: `924.28 [852.55, 996.00]` (mes 1) → `923.97 [748.67, 1,099.26]` (mes 6).
- **Limitación conocida para el Agente de IA:** Las variables `X, Y, Z` y `Equipo 1, Equipo 2` están **anonimizadas** (el dataset no especifica si corresponden a acero, cobre, grúa, excavadora, etc.). La tool `buscar_noticias_mercado` está creada y registrada, pero **no ejecuta búsquedas automáticas** hasta que se defina qué materiales y equipos reales representan.

---

## 4. Estructura del repositorio

```text
├── AGENTS.md                 # Este documento (contexto y reglas para agentes)
├── PLAN.md                   # Plan maestro paso a paso para completar la prueba
├── README.md                 # Guía rápida y resumen ejecutivo del repositorio
├── data/                     # CSVs fuente (X, Y, Z, historico_equipos)
├── notebooks/                # 01 EDA -> 02 Selección -> 03 Modelos y pronóstico
├── assets/                   # Gráficos exportados para informes y README
├── output/                   # Salidas del pipeline (forecast.csv, modelo_coeficientes.json)
├── src/
│   ├── config/               # settings.py (.env) y logger.py
│   ├── pipeline/             # Limpieza, análisis, pronóstico y exportación
│   ├── agent/                # Herramientas, agente LangChain y servidor Starlette
│   └── ui/                   # Interfaz web modular (index.html, styles.css, app.js)
├── docs/
│   ├── 01-caso/              # Enunciado original (MD y PDF)
│   ├── 03-informes/          # Informe final del caso
│   └── 04-arquitectura/      # Arquitectura Azure + costos + ML vs Agente
└── terraform/                # IaC Azure modular (base / composition / environments)
```

---

## 5. Comandos de verificación

```bash
# Ejecutar notebooks completos
uv run jupyter nbconvert --to notebook --execute --inplace notebooks/01-analisis-exploratorio-eda.ipynb
uv run jupyter nbconvert --to notebook --execute --inplace notebooks/02-seleccion-variables.ipynb
uv run jupyter nbconvert --to notebook --execute --inplace notebooks/03-modelos-predictivos.ipynb

# Ejecutar pipeline Python y levantar agente
uv run python -m src.pipeline.main
uv run python -m uvicorn src.agent.app:app --port 8501

# Validar Terraform (por entorno)
terraform -chdir=terraform/environments/dev fmt -check -recursive
terraform -chdir=terraform/environments/dev validate
```
