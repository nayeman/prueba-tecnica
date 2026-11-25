"""
src/agent/tools.py — Herramientas del Agente de IA (Entregable 3)
==================================================================
Tools disponibles para el agente LangChain:
  - consultar_forecast        -> pronóstico mensual + intervalos IC 80% y 95%
  - consultar_hallazgos_eda   -> ecuaciones calibradas, R² y RMSE del modelo OLS
  - buscar_noticias_mercado   -> búsqueda web de noticias sobre materias primas
"""

import csv
import json
from collections import defaultdict

from langchain.tools import tool

from src.config import FORECAST_PATH, MODELO_PATH, get_logger

logger = get_logger(__name__)


@tool
def consultar_forecast(equipo: str) -> str:
    """
    Retorna el pronóstico mensual de costos e intervalos de confianza (80% y 95%)
    para el equipo solicitado ('Equipo1' o 'Equipo2').
    """
    if not FORECAST_PATH.exists():
        return "El forecast aún no existe. Ejecuta: uv run python -m src.pipeline.forecast"

    norm = equipo.strip().lower().replace(" ", "").replace("_", "")
    if norm in ("equipo1", "1", "equipouno"):
        prefix = "Equipo1"
    elif norm in ("equipo2", "2", "equipodos"):
        prefix = "Equipo2"
    else:
        return f"Equipo '{equipo}' no reconocido. Usa 'Equipo1' o 'Equipo2'."

    monthly: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    cols = ("mean", "lower_80", "upper_80", "lower_95", "upper_95")
    with open(FORECAST_PATH, newline="") as f:
        for row in csv.DictReader(f):
            mes = row["Date"][:7]
            for c in cols:
                monthly[mes][c].append(float(row[f"{prefix}_{c}"]))

    avg = lambda xs: sum(xs) / len(xs)
    lines = [
        f"Pronóstico mensual — {prefix}",
        f"{'Mes':<8} {'Esperado':>10} {'IC 80%':>21} {'IC 95%':>21}",
        "-" * 64,
    ]
    for mes, d in sorted(monthly.items()):
        lines.append(
            f"{mes:<8} ${avg(d['mean']):>8.2f} "
            f"[${avg(d['lower_80']):>7.2f} - ${avg(d['upper_80']):>7.2f}] "
            f"[${avg(d['lower_95']):>7.2f} - ${avg(d['upper_95']):>7.2f}]"
        )
    return "\n".join(lines)


@tool
def consultar_hallazgos_eda(pregunta: str = "") -> str:
    """
    Retorna los hallazgos del análisis exploratorio y la regresión OLS:
    ecuaciones, R², RMSE y qué materias primas son significativas o ruido.
    """
    if MODELO_PATH.exists():
        with open(MODELO_PATH) as f:
            coefs = json.load(f)

        lines = ["Hallazgos del Análisis de Regresión OLS"]
        for nombre, info in coefs.items():
            lines.append(f"\n{nombre}: R² = {info['r2']} | RMSE = {info['rmse']}")
            lines.append(f"  Variables significativas: {', '.join(info['variables'])}")
            for var, beta in info["coeficientes"].items():
                lines.append(f"  {var:<12} beta = {beta:.4f}")
        lines.append("\nConclusión:")
        lines.append("  - Equipo 1: ~80% Materia Prima Y + ~20% X (Z descartada, p = 0.9989).")
        lines.append("  - Equipo 2: ~33% X + ~34% Y + ~33% Z (todas significativas).")
        return "\n".join(lines)

    return (
        "Hallazgos OLS (ejecuta `uv run python -m src.pipeline.analysis` para generar el JSON):\n"
        "- Equipo 1: Precio = -0.08 + 0.20*X + 0.80*Y (R²=0.9947, RMSE=8.27; Z descartada).\n"
        "- Equipo 2: Precio = 1.23 + 0.33*X + 0.34*Y + 0.33*Z (R²=0.9915, RMSE=15.67)."
    )


@tool
def buscar_noticias_mercado(query: str) -> str:
    """
    Busca noticias recientes del mercado de materias primas o contexto económico
    para complementar el pronóstico cuantitativo.
    """
    try:
        from ddgs import DDGS

        resultados = list(DDGS().news(query, max_results=4))
        if resultados:
            return "\n".join(
                [f"Noticias sobre '{query}':"]
                + [f"{i}. {r.get('title', '')} ({r.get('source', '')}) — {r.get('body', '')[:160]}" for i, r in enumerate(resultados, 1)]
            )
    except Exception as e:
        logger.debug("Fallback RSS tras error en ddgs.news: %s", e)

    try:
        import urllib.parse
        import urllib.request
        import xml.etree.ElementTree as ET

        url = f"https://news.google.com/rss/search?q={urllib.parse.quote(query)}&hl=es-419&gl=CO&ceid=CO:es-419"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            items = ET.fromstring(resp.read()).findall(".//item")[:4]
        if not items:
            return f"Sin noticias recientes para: '{query}'"
        return "\n".join(
            [f"Noticias sobre '{query}':"]
            + [f"{i}. {it.findtext('title', '')} ({it.findtext('pubDate', '')[:16]})" for i, it in enumerate(items, 1)]
        )
    except Exception as e:
        logger.warning("Error en búsqueda web: %s", e)
        return f"No se pudo consultar noticias externas: {e}"


TOOLS = [consultar_forecast, consultar_hallazgos_eda, buscar_noticias_mercado]
