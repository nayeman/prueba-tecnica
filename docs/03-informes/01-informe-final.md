# Informe Final — Gestión de Costos Operativos en Proyectos de Construcción

> **Resumen ejecutivo:** El análisis sobre más de 13 años de precios diarios (`2010–2023`) demuestra que el **Equipo 1** depende de **MP X (~20%)** y **MP Y (~80%)** (`R²_adj = 0.9947`, descartando `Z`), mientras el **Equipo 2** depende en partes casi iguales de **X, Y y Z (~33% cada una)** (`R²_adj = 0.9915`). La **Regresión Lineal** sobre promedios mensuales superó a Random Forest y SARIMAX en backtesting de 12 meses (`MAPE Test = 0.32%` y `0.14%`), proyectando costos estables a 6 meses con bandas de incertidumbre al 95%.

---

## 1. Explicación del caso

Una empresa constructora enfrenta desviaciones frecuentes en su presupuesto porque el costo de adquisición de dos equipos críticos (**Equipo 1** y **Equipo 2**) cambia con el tiempo y no cuenta con una forma sistemática de anticiparlo.

La gerencia sospecha que los precios de ambos equipos responden a materias primas del mercado industrial (aquí registradas de forma anónima como **`X`**, **`Y`** y **`Z`**). El objetivo de esta consultoría es comprobar con datos qué insumos explican realmente a cada equipo, descartar ruido, proyectar los costos de los próximos **6 meses** cuantificando la incertidumbre y entregar una herramienta conversacional junto con su arquitectura cloud en Azure.

---

## 2. Supuestos

- **Fuente consolidada y calidad:** Se trabajó sobre `data/historico_equipos.csv` (`3,530` registros diarios en días hábiles, del `2010-01-04` al `2023-08-31`, con `0` valores nulos), validado contra `X.csv`, `Y.csv` y `Z.csv`.
- **Relación estructural estable:** Durante los 13 años analizados, la relación entre los precios de insumos y equipos es lineal y contemporánea (`lag = 0` días).
- **Horizonte de 6 meses:** Se agregaron las series a promedios mensuales (`164` meses) para alinearlas con la planeación presupuestal de obra y evitar que la incertidumbre de largo plazo vuelva inmanejables las bandas de predicción.
- **Variables externas no observadas:** Los archivos no incluyen tasa de cambio, fletes, aranceles ni nombres comerciales reales de los materiales `X, Y, Z` o de los equipos.

---

## 3. Formas para resolver el caso y la opción tomada en esta prueba

Se evaluaron tres alternativas sobre el último año histórico reservado como prueba (`2022-09` a `2023-08`, sin fuga de datos):

| Alternativa | Ventaja | Limitación observada | Decisión |
|---|---|---|---|
| **Regresión Lineal múltiple + ETS en insumos** | Explicable para negocio (`R²_adj > 0.99`), menor error en test (`MAPE 0.32%` y `0.14%`), cero sobreajuste (`Train ≈ Test`). | Asume que los coeficientes lineales se mantienen en el corto plazo. | **Elegida** |
| **SARIMAX(1,1,1) con exógenas** | Captura dinámica autorregresiva además de los insumos. | Prácticamente empata en precisión (`MAPE 0.33%` y `0.14%`) con mayor complejidad operativa. | Descartada como principal |
| **Random Forest** | Captura relaciones no lineales complejas. | Falla al extrapolar niveles fuera del rango de entrenamiento (`MAPE Test = 1.28%` en Equipo 2 vs `0.14%` lineal). | Descartada |

**Cómo resolvimos la predicción sin hacer trampa:** Como en el mundo real no conocemos el precio futuro de `X, Y, Z`, primero proyectamos cada materia prima a 6 meses con **Suavizamiento Exponencial amortiguado (`ExponentialSmoothing`)** y luego alimentamos la regresión lineal de cada equipo propagando ambas fuentes de incertidumbre (error del modelo + error creciente de los insumos).

---

## 4. Resultados del análisis de los datos y los modelos

### Exploración inicial (EDA)

- **Volatilidad relativa (`CV`):** `MP X` es la más volátil porcentualmente (`32.25%`) y `MP Z` la más estable (`18.31%`). Entre equipos, el `Equipo 1` varía más en proporción (`24.71%` vs `19.11%`).
- **Outliers (`1.5 × IQR`):** `MP Y` (`8.24%`) y `Equipo 1` (`6.32%`) concentran los valores atípicos altos por el alza 2021–2023; `MP X` tiene `0` outliers.
- **Transmisión inmediata:** Sobre variaciones diarias, la mayor correlación ocurre en **`lag = 0` días** (`r = 0.38` para `Y→Equipo 1` y `r = 0.40` para `Z→Equipo 2`).

![Evolución histórica de precios](../../assets/series_tiempo.png)

![Matriz de correlación de Pearson](../../assets/correlaciones.png)

### Selección de variables y validación estadística

A simple vista en el EDA parecía que `Equipo 1` dependía solo de `Y` (`0.997`), `Equipo 2` solo de `Z` (`0.983`) y que `X` era ruido (`~0.52`). Las pruebas formales revelaron la estructura completa:

1. **Estabilidad en el tiempo:** En ventanas móviles anuales (`252` días hábiles), `MP Y` con `Equipo 1` y `MP Z` con `Equipo 2` sostienen correlaciones positivas durante los 13 años completos.
2. **Sin variables repetidas (`VIF < 5`) ni relaciones casuales (Cointegración):** Las tres materias primas tienen `VIF` bajo (`X = 1.34`, `Y = 3.61`, `Z = 3.54`), confirmando que no se pisan entre sí. Además, la cointegración de Engle-Granger (`p < 0.02`) prueba que los precios están ligados a largo plazo y no es una simple coincidencia por inflación.
3. **Regresión múltiple (`OLS`):** Al evaluar los tres insumos juntos rescatamos a **`Price_X`** como predictor real de ambos equipos:

| Equipo | Beta `Price_X` | Beta `Price_Y` | Beta `Price_Z` | Constante | `R²_adj` | Variable descartada |
|---|---:|---:|---:|---:|---:|---|
| **Equipo 1** | `0.1987` *(p < 0.001)* | `0.8003` *(p < 0.001)* | `0.0000` *(p = 0.999)* | `-0.0824` | **0.9947** | **`Price_Z`** (ruido) |
| **Equipo 2** | `0.3333` *(p < 0.001)* | `0.3362` *(p < 0.001)* | `0.3318` *(p < 0.001)* | `1.2278` | **0.9915** | Ninguna |

![Estabilidad temporal de correlaciones](../../assets/estabilidad_252d.png)

![Pesos OLS por equipo](../../assets/pesos_ols.png)

### Backtesting temporal (12 meses fuera de muestra)

Entrenando con `152` meses (`2010-01` a `2022-08`) y evaluando en los últimos `12` meses (`2022-09` a `2023-08`), la **Regresión Lineal** logra la mejor precisión sin señales de sobreajuste:

| Equipo | Modelo | MAPE Train | MAPE Test | MAE Test | RMSE Test |
|---|---|---:|---:|---:|---:|
| **Equipo 1** | **Regresión Lineal** | `0.30%` | **`0.32%`** | **`1.54`** | **`1.73`** |
| **Equipo 1** | SARIMAX | `0.30%` | `0.33%` | `1.56` | `1.76` |
| **Equipo 1** | Random Forest | `0.35%` | `0.56%` | `2.62` | `3.18` |
| **Equipo 2** | **Regresión Lineal** | `0.25%` | **`0.14%`** | **`1.38`** | **`1.69`** |
| **Equipo 2** | SARIMAX | `0.26%` | `0.14%` | `1.41` | `1.69` |
| **Equipo 2** | Random Forest | `0.44%` | `1.28%` | `12.55` | `15.99` |

![Backtesting 12 meses](../../assets/backtesting_12m.png)

---

## 5. Proyección de costos y horizonte de predicción

**¿Por qué elegimos un horizonte de 6 meses?**
- **Utilidad para la obra:** `1–2` meses es demasiado corto para negociar contratos o planear fases de ejecución; `6` meses cubre un semestre operativo completo.
- **Límite matemático de incertidumbre:** Como las materias primas son series volátiles sin nivel fijo, el abanico de riesgo (`IP 95%`) crece con la raíz del tiempo (pasa de `±11%` en el Mes 1 a `±28%` en el Mes 6 para Equipo 1). A `12` o `24` meses la banda superaría `±40%–60%`, perdiendo valor práctico para presupuestar.
- **Respaldo empírico:** Tenemos `164` meses de historia y probamos el modelo en `12` meses completos fuera de muestra; proyectar `6` meses es conservador y confiable.

Proyectando primero `X, Y, Z` para los próximos **6 meses** (`2023-09` a `2024-02`) y propagando la incertidumbre total (`output/forecast.csv`):

| Mes | Equipo 1 Esperado | Equipo 1 IC 80% | Equipo 1 IP 95% | Equipo 2 Esperado | Equipo 2 IC 80% | Equipo 2 IP 95% |
|---|---:|---|---|---:|---|---|
| **2023-09** | `461.60` | `[427.39 – 495.80]` | `[409.29 – 513.91]` | `924.28` | `[877.38 – 971.17]` | `[852.55 – 996.00]` |
| **2023-10** | `461.24` | `[412.92 – 509.56]` | `[387.34 – 535.14]` | `924.21` | `[857.97 – 990.44]` | `[822.91 – 1,025.50]` |
| **2023-11** | `460.95` | `[401.80 – 520.11]` | `[370.48 – 551.42]` | `924.14` | `[843.06 – 1,005.23]` | `[800.14 – 1,048.15]` |
| **2023-12** | `460.72` | `[392.43 – 529.02]` | `[356.28 – 565.17]` | `924.08` | `[830.47 – 1,017.69]` | `[780.92 – 1,067.24]` |
| **2024-01** | `460.54` | `[384.19 – 536.88]` | `[343.78 – 577.30]` | `924.02` | `[819.38 – 1,028.67]` | `[763.99 – 1,084.06]` |
| **2024-02** | `460.39` | `[376.76 – 544.02]` | `[332.50 – 588.29]` | `923.97` | `[809.34 – 1,038.59]` | `[748.67 – 1,099.26]` |

![Proyección a 6 meses con IP 95%](../../assets/proyeccion_6m.png)

> **Lectura para planeación financiera:** El escenario base es estable alrededor de `461` (Equipo 1) y `924` (Equipo 2), pero el abanico de riesgo (`IP 95%`) se ensancha mes a mes conforme crece la incertidumbre sobre los insumos futuros. Se recomienda presupuestar sobre la estimación central y reservar contingencia hasta el límite superior del IC 80% o IP 95% según la aversión al riesgo de la obra.

---

## 6. Futuros ajustes o mejoras

- **Identificar nombres reales de insumos y equipos:** Mapear `X, Y, Z` (ej. acero, cobre, aluminio) y `Equipo 1, 2` para activar de inmediato la búsqueda automática de noticias de mercado en el Agente de IA.
- **Incorporar variables macroeconómicas:** Sumar TRM, costos logísticos o índices de inflación sectorial si la compra es importada.
- **Reentrenamiento continuo:** Automatizar la ingesta en ADLS Gen2 (`X.csv` y `Y.csv` ya traen fechas posteriores a `2023-08`) y disparar alertas cuando el precio real supere el límite superior del IC 80%.

---

## 7. Apreciaciones y comentarios del caso

- **La importancia del análisis multivariado:** Quedarse solo con correlaciones simples habría llevado a descartar a `MP X`, perdiendo un componente real que explica el `20%` del Equipo 1 y un tercio del Equipo 2.
- **Estrategia diferenciada de compras:** Para controlar el **Equipo 1**, el foco principal debe estar en cubrir el riesgo de **MP Y** (`~80%`); para el **Equipo 2**, conviene diversificar cobertura por igual en los tres insumos (`X, Y, Z`).
- **Transparencia en el Agente de IA:** Como las materias primas (`X, Y, Z`) y equipos (`Equipo 1, 2`) están anonimizados, la herramienta de búsqueda de noticias externas se dejó en pausa intencional para evitar inventar correspondencias con insumos reales; se activa de inmediato en cuanto negocio confirme los nombres.
- **Agente e infraestructura listos:** El repositorio separa de forma limpia exploración ([`notebooks/`](../../notebooks/)), pipeline reproducible ([`src/pipeline/`](../../src/pipeline/)), asistente conversacional ([`src/agent/`](../../src/agent/)) e infraestructura Azure en [`terraform/`](../../terraform/README.md) (ver detalle de arquitectura, costos y diferencia entre IA convencional vs. Agente de IA en [`01-arquitectura-cloud-azure.md`](../04-arquitectura/01-arquitectura-cloud-azure.md)).
