"""
src/agent/tools.py — Herramientas del Agente de IA
=================================================
Tools disponibles para el agente LangChain:
  - consultar_forecast       -> pronóstico mensual a 6 meses + intervalos IC 80% y 95%
  - consultar_hallazgos_eda  -> ecuaciones OLS, VIF, cointegración y métricas de backtesting
  - buscar_noticias_mercado  -> preparada para búsqueda externa (en pausa por insumos anónimos)
  - explicar_diferencia_ia   -> explica IA convencional vs. Agente de IA en este caso
"""

import csv
import json
from collections import defaultdict

from langchain.tools import tool

from src.config import BACKTEST_PATH, FORECAST_PATH, MODELO_PATH, get_logger

logger = get_logger(__name__)


@tool
def consultar_forecast(equipo: str) -> str:
    """Retorna el pronóstico mensual a 6 meses (IC 80% y 95%) para 'Equipo1' o 'Equipo2'."""
    if not FORECAST_PATH.exists():
        return "El forecast aún no existe. Ejecuta: uv run python -m src.pipeline.main"

    normalized = equipo.strip().lower().replace(" ", "").replace("_", "")
    if normalized in ("equipo1", "1", "equipouno"):
        prefix = "Equipo1"
    elif normalized in ("equipo2", "2", "equipodos"):
        prefix = "Equipo2"
    else:
        return f"Equipo '{equipo}' no reconocido. Usa 'Equipo1' o 'Equipo2'."

    monthly: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    cols = ("mean", "lower_80", "upper_80", "lower_95", "upper_95")
    with open(FORECAST_PATH, newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            month = row["Date"][:7]
            for col in cols:
                monthly[month][col].append(float(row[f"{prefix}_{col}"]))

    lines = [
        f"### Pronóstico mensual — {prefix}",
        "| Mes | Esperado | IC 80% | IP 95% |",
        "|---|---:|---|---|",
    ]
    for month, bucket in sorted(monthly.items()):
        mean_val = sum(bucket["mean"]) / len(bucket["mean"])
        lo80 = sum(bucket["lower_80"]) / len(bucket["lower_80"])
        hi80 = sum(bucket["upper_80"]) / len(bucket["upper_80"])
        lo95 = sum(bucket["lower_95"]) / len(bucket["lower_95"])
        hi95 = sum(bucket["upper_95"]) / len(bucket["upper_95"])
        lines.append(
            f"| {month} | ${mean_val:.2f} | ${lo80:.2f} – ${hi80:.2f} | ${lo95:.2f} – ${hi95:.2f} |"
        )
    return "\n".join(lines)


@tool
def consultar_hallazgos_eda(pregunta: str = "") -> str:
    """Retorna hallazgos del EDA, VIF, cointegración, pesos OLS y métricas de backtesting."""
    if not MODELO_PATH.exists():
        return "Aún no se ha generado el resumen del modelo. Ejecuta: uv run python -m src.pipeline.main"

    with open(MODELO_PATH, encoding="utf-8") as file:
        summary = json.load(file)

    lines = ["Hallazgos Estadísticos y de Modelado"]
    if "vif" in summary:
        vif_text = ", ".join(f"{k}={v}" for k, v in summary["vif"].items())
        lines.append(f"VIF (colinealidad < 5): {vif_text}")

    for name, info in summary.get("equipos", {}).items():
        lines.append(
            f"\n{name}: R²_adj = {info['r2_adj']} | RMSE diario = {info['rmse_diario']} | "
            f"Variables = {', '.join(info['variables'])}"
        )
        for var, beta in info["coeficientes"].items():
            lines.append(f"  {var:<12} beta = {beta:.4f}")

    if BACKTEST_PATH.exists():
        with open(BACKTEST_PATH, encoding="utf-8") as file:
            backtest = json.load(file)
        lines.append("\nBacktesting 12 meses (mensual):")
        for row in backtest:
            lines.append(
                f"  {row['equipo']} | {row['modelo']:<16} | "
                f"MAPE Train={row['mape_train_pct']}% | MAPE Test={row['mape_test_pct']}% | MAE={row['mae_test']}"
            )

    lines.append("\nConclusión clave:")
    lines.append("  - Equipo 1: ~20% X + ~80% Y (Z descartada, p = 0.999).")
    lines.append("  - Equipo 2: ~33% X + ~34% Y + ~33% Z (todas significativas, p < 0.001).")
    return "\n".join(lines)


@tool
def buscar_noticias_mercado(query: str = "") -> str:
    """Herramienta de búsqueda externa en pausa hasta conocer los nombres reales de X, Y, Z y los equipos."""
    logger.info("Solicitud de búsqueda externa recibida (en pausa por anonimización): %s", query)
    return (
        "La búsqueda automática de noticias de mercado está en pausa de forma intencional: "
        "en los datos entregados las materias primas (`X`, `Y`, `Z`) y los equipos (`Equipo 1`, `Equipo 2`) "
        "están anonimizados y no se especifica a qué insumo o maquinaria real corresponden (por ejemplo acero, cobre o aluminio). "
        "Para evitar traer noticias irrelevantes o inventar correspondencias, esta herramienta se activará una vez negocio "
        "confirme los nombres reales de cada variable."
    )


@tool
def explicar_diferencia_ia(pregunta: str = "") -> str:
    """Explica la diferencia entre IA convencional (modelos ML) y un Agente de IA en esta solución."""
    return (
        "Diferencia clave en esta solución:\n"
        "1. IA convencional (Regresión Lineal + Suavizamiento Exponencial): recibe datos numéricos históricos "
        "y calcula un resultado fijo (coeficientes y pronóstico de precios a 6 meses).\n"
        "2. Agente de IA (este asistente con LangChain): razona sobre la pregunta del usuario, decide de forma "
        "autónoma qué herramienta usar (forecast, hallazgos estadísticos o búsqueda externa), conserva memoria "
        "de la conversación y traduce cifras técnicas en recomendaciones claras de negocio."
    )


TOOLS = [consultar_forecast, consultar_hallazgos_eda, buscar_noticias_mercado, explicar_diferencia_ia]
