"""
src/agent/tools.py — Herramientas del Agente de Costos
====================================================
Tools disponibles para el agente LangChain:
  - consultar_forecast       -> pronóstico mensual a 6 meses + referencia actual + rangos 80%/95%
  - consultar_hallazgos_eda  -> relación de insumos (X, Y, Z) por equipo y precisión histórica
  - buscar_noticias_mercado  -> preparada para búsqueda externa (en pausa por insumos anónimos)
"""

import csv
import json
from collections import defaultdict
from datetime import datetime

from langchain.tools import tool

from src.config import BACKTEST_PATH, DATA_DIR, FORECAST_PATH, MODELO_PATH, get_logger

logger = get_logger(__name__)


def _get_last_monthly_actual(prefix: str) -> tuple[str, float] | None:
    """Retorna (mes, promedio_mensual) del último mes real registrado para el equipo."""
    hist_path = DATA_DIR / "historico_equipos.csv"
    if not hist_path.exists():
        return None

    monthly: dict[str, list[float]] = defaultdict(list)
    with open(hist_path, newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            try:
                date = datetime.strptime(row["Date"], "%Y-%m-%d")
                value = float(row[f"Price_{prefix}"])
            except (KeyError, ValueError):
                continue
            monthly[date.strftime("%Y-%m")].append(value)

    if not monthly:
        return None
    last_month = max(monthly)
    values = monthly[last_month]
    return last_month, sum(values) / len(values)


@tool
def consultar_forecast(equipo: str) -> str:
    """Retorna la referencia actual y el pronóstico a 6 meses (estimación central, límites 80% y 95%) para 'Equipo1' o 'Equipo2'."""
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

    sorted_months = sorted(monthly.items())
    actual_info = _get_last_monthly_actual(prefix)
    last_val = actual_info[1] if actual_info else None

    lines = [f"{prefix} — Pronóstico 6 meses"]
    if actual_info:
        lines.append(f"Valor actual ({actual_info[0]}): ${actual_info[1]:.2f}")

    for idx, (month, bucket) in enumerate(sorted_months, start=1):
        mean_val = sum(bucket["mean"]) / len(bucket["mean"])
        lo80 = sum(bucket["lower_80"]) / len(bucket["lower_80"])
        hi80 = sum(bucket["upper_80"]) / len(bucket["upper_80"])
        lo95 = sum(bucket["lower_95"]) / len(bucket["lower_95"])
        hi95 = sum(bucket["upper_95"]) / len(bucket["upper_95"])
        delta_txt = ""
        if last_val is not None:
            delta_pct = (mean_val - last_val) / last_val * 100
            direction = "sube" if delta_pct > 0 else "baja"
            delta_txt = f" | vs actual: {delta_pct:+.2f}% ({direction})"
        lines.append(
            f"Mes {idx} ({month}): Estimación central ${mean_val:.2f}{delta_txt} | "
            f"IC 80% [${lo80:.2f} a ${hi80:.2f}] | "
            f"Límite inferior 95%: ${lo95:.2f} | Límite superior 95%: ${hi95:.2f}"
        )
    return "\n".join(lines)


@tool
def consultar_hallazgos_eda(pregunta: str = "") -> str:
    """Retorna qué materias primas explican cada equipo, qué insumo es ruido y el error histórico."""
    if not MODELO_PATH.exists():
        return "Aún no se ha generado el resumen del modelo. Ejecuta: uv run python -m src.pipeline.main"

    with open(MODELO_PATH, encoding="utf-8") as file:
        summary = json.load(file)

    lines = ["Hallazgos sobre insumos y equipos:"]
    for name, info in summary.get("equipos", {}).items():
        lines.append(
            f"- {name}: R²_adj = {info['r2_adj']} | Insumos relevantes = {', '.join(info['variables'])}"
        )
        for var, beta in info["coeficientes"].items():
            if var != "const":
                lines.append(f"  * Peso de {var}: {beta:.4f}")

    if BACKTEST_PATH.exists():
        with open(BACKTEST_PATH, encoding="utf-8") as file:
            backtest = json.load(file)
        for row in backtest:
            if row["modelo"] == "Regresión Lineal":
                lines.append(
                    f"- Precisión {row['equipo']} (últimos 12 meses): MAPE = {row['mape_test_pct']}% (MAE = ${row['mae_test']})"
                )

    lines.append("- Descarte: en Equipo 1, la materia prima Z no influye (p = 0.999).")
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


TOOLS = [consultar_forecast, consultar_hallazgos_eda, buscar_noticias_mercado]
