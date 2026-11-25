"""
src/pipeline/main.py — Punto de entrada del pipeline analítico
==============================================================
Ejecuta en orden el Entregable 1 (EDA + OLS) y el Entregable 2 (Forecast).

Uso:
    uv run python -m src.pipeline.main
"""

from src.config import get_logger
from src.pipeline import run_analysis, run_forecast

logger = get_logger(__name__)


def main() -> None:
    """Ejecuta el pipeline completo de análisis y proyección de costos."""
    logger.info("Iniciando pipeline completo...")
    run_analysis()
    run_forecast()
    logger.info("Pipeline finalizado. Resultados disponibles en output/")


if __name__ == "__main__":
    main()
