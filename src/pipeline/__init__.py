"""Paquete del pipeline analítico (EDA/OLS + Forecast)."""

from src.pipeline.analysis import main as run_analysis
from src.pipeline.forecast import main as run_forecast

__all__ = ["run_analysis", "run_forecast"]
