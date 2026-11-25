"""
src/pipeline/forecast.py — Entregable 2: Proyección de Costos con Intervalos de Confianza
==========================================================================================
Proyecta las materias primas 6 meses con ARIMA(1,1,1), aplica las ecuaciones
calibradas por src.pipeline.analysis y propaga bandas de confianza del 80% y 95%.

Ejecutar:
    uv run python -m src.pipeline.forecast
"""

import json
import warnings

import matplotlib.pyplot as plt
import pandas as pd
from statsmodels.tsa.statespace.sarimax import SARIMAX

from src.config import FORECAST_PATH, MODELO_PATH, OUTPUT_DIR, get_logger
from src.pipeline.analysis import cargar_historico

logger = get_logger(__name__)
warnings.filterwarnings("ignore")

MESES = 6
STEPS = MESES * 21  # ~21 días hábiles por mes


def forecast_serie(serie: pd.Series, steps: int = STEPS) -> pd.DataFrame:
    """Ajusta SARIMAX(1,1,1) y retorna mean e intervalos al 80% y 95%."""
    fit = SARIMAX(serie, order=(1, 1, 1), enforce_stationarity=False).fit(disp=False)
    p80 = fit.get_forecast(steps).summary_frame(alpha=0.20)
    p95 = fit.get_forecast(steps).summary_frame(alpha=0.05)
    return pd.DataFrame({
        "mean": p95["mean"],
        "lower_80": p80["mean_ci_lower"],
        "upper_80": p80["mean_ci_upper"],
        "lower_95": p95["mean_ci_lower"],
        "upper_95": p95["mean_ci_upper"],
    })


def proyectar_equipos(
    fc_mp: dict[str, pd.DataFrame],
    coefs: dict,
) -> dict[str, pd.DataFrame]:
    """Propaga pronósticos e intervalos de materias primas a cada equipo."""
    resultados: dict[str, pd.DataFrame] = {}
    for eq, info in coefs.items():
        c = info["coeficientes"]
        acc = {k: c.get("const", 0.0) for k in ("mean", "lower_80", "upper_80", "lower_95", "upper_95")}
        for var in info["variables"]:
            beta = c[var]
            fc = fc_mp[var]
            acc["mean"] = acc["mean"] + beta * fc["mean"]
            for lvl in ("80", "95"):
                lo, hi = (f"lower_{lvl}", f"upper_{lvl}") if beta >= 0 else (f"upper_{lvl}", f"lower_{lvl}")
                acc[f"lower_{lvl}"] = acc[f"lower_{lvl}"] + beta * fc[lo]
                acc[f"upper_{lvl}"] = acc[f"upper_{lvl}"] + beta * fc[hi]
        resultados[eq] = pd.DataFrame({k: v.values for k, v in acc.items()})
    return resultados


def graficar_forecast(df_hist: pd.DataFrame, fechas: pd.DatetimeIndex, fc: pd.DataFrame, equipo: str) -> None:
    """Guarda gráfica con histórico reciente, proyección y bandas IC 80%/95%."""
    color = "#E53935" if equipo == "Equipo1" else "#7B1FA2"
    hist = df_hist[df_hist["Date"] >= "2021-01-01"]

    fig, ax = plt.subplots(figsize=(13, 5))
    ax.plot(hist["Date"], hist[f"Price_{equipo}"], color=color, linewidth=1.5, label="Histórico")
    ax.fill_between(fechas, fc["lower_95"], fc["upper_95"], alpha=0.15, color=color, label="IC 95%")
    ax.fill_between(fechas, fc["lower_80"], fc["upper_80"], alpha=0.30, color=color, label="IC 80%")
    ax.plot(fechas, fc["mean"], color=color, linewidth=2, linestyle="--", label="Pronóstico")
    ax.axvline(df_hist["Date"].max(), color="gray", linestyle=":", linewidth=1)
    ax.set_title(f"Proyección de Costos — {equipo} ({MESES} meses)")
    ax.set_xlabel("Fecha")
    ax.set_ylabel("Precio estimado")
    ax.legend()
    plt.tight_layout()
    fig.savefig(str(OUTPUT_DIR / f"forecast_{equipo.lower()}.png"), dpi=150)
    plt.close(fig)


def main() -> None:
    """Ejecuta la proyección de 6 meses y guarda CSV + gráficas."""
    if not MODELO_PATH.exists():
        raise FileNotFoundError(f"Ejecuta primero: uv run python -m src.pipeline.analysis ({MODELO_PATH})")

    with open(MODELO_PATH) as f:
        coefs = json.load(f)

    df = cargar_historico()
    fechas = pd.bdate_range(start=df["Date"].max() + pd.Timedelta(days=1), periods=STEPS)

    logger.info("Proyectando materias primas X, Y, Z (%d pasos)...", STEPS)
    fc_mp = {col: forecast_serie(df[col], STEPS) for col in ("Price_X", "Price_Y", "Price_Z")}
    forecast_equipos = proyectar_equipos(fc_mp, coefs)

    out = pd.DataFrame({"Date": fechas})
    for eq, fc in forecast_equipos.items():
        fc.index = fechas
        mensual = fc.resample("ME").mean().round(2)
        logger.info("Pronóstico mensual %s:\n%s", eq, mensual.to_string())
        graficar_forecast(df, fechas, fc, eq)
        for col in fc.columns:
            out[f"{eq}_{col}"] = fc[col].values

    out.round(2).to_csv(FORECAST_PATH, index=False)
    logger.info("Forecast guardado en %s", FORECAST_PATH)


if __name__ == "__main__":
    main()
