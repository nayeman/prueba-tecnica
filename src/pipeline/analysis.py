"""
src/pipeline/analysis.py — Carga, EDA, Validación Estadística y OLS
===================================================================
Carga las fuentes históricas, valida colinealidad (VIF), cointegración y
regresión múltiple (OLS), exporta coeficientes en output/ y gráficas en assets/.

Uso:
    uv run python -m src.pipeline.analysis
"""

import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import statsmodels.api as sm
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.tsa.stattools import coint

from src.config import ASSETS_DIR, DATA_DIR, MODELO_PATH, get_logger

logger = get_logger(__name__)

RAW_MATERIAL_COLS = ["Price_X", "Price_Y", "Price_Z"]
EQUIPMENT_COLS = ["Price_Equipo1", "Price_Equipo2"]
SELECTED_VARIABLES = {
    "Price_Equipo1": ["Price_X", "Price_Y"],  # Price_Z descartada (p = 0.999)
    "Price_Equipo2": ["Price_X", "Price_Y", "Price_Z"],
}


def load_raw_sources() -> dict[str, pd.DataFrame]:
    """Carga X.csv, Y.csv y Z.csv normalizando sus formatos particulares."""
    raw_x = pd.read_csv(DATA_DIR / "X.csv")
    raw_x["Date"] = pd.to_datetime(raw_x["Date"])
    raw_x = raw_x.rename(columns={"Price": "Price_X"}).sort_values("Date").reset_index(drop=True)

    # Y.csv usa BOM UTF-8, ';' como separador, coma decimal y fecha D/M/YYYY.
    raw_y = pd.read_csv(DATA_DIR / "Y.csv", sep=";", encoding="utf-8-sig", decimal=",")
    raw_y.columns = raw_y.columns.str.strip()
    raw_y["Date"] = pd.to_datetime(raw_y["Date"], dayfirst=True)
    raw_y = raw_y.rename(columns={"Price": "Price_Y"}).sort_values("Date").reset_index(drop=True)

    # Z.csv trae columnas invertidas (Price, Date).
    raw_z = pd.read_csv(DATA_DIR / "Z.csv")
    raw_z["Date"] = pd.to_datetime(raw_z["Date"])
    raw_z = raw_z.rename(columns={"Price": "Price_Z"})[["Date", "Price_Z"]].sort_values("Date").reset_index(drop=True)

    return {"X": raw_x, "Y": raw_y, "Z": raw_z}


def load_historical_prices() -> pd.DataFrame:
    """Carga historico_equipos.csv ordenado cronológicamente."""
    daily_prices = pd.read_csv(DATA_DIR / "historico_equipos.csv", parse_dates=["Date"])
    daily_prices = daily_prices.sort_values("Date").reset_index(drop=True)
    logger.info(
        "Histórico cargado: %d filas (%s -> %s)",
        len(daily_prices),
        daily_prices["Date"].min().date(),
        daily_prices["Date"].max().date(),
    )
    return daily_prices


def save_eda_and_selection_charts(daily_prices: pd.DataFrame, ols_models: dict) -> None:
    """Guarda en assets/ las gráficas clave del EDA y selección de variables."""
    sns.set_theme(style="whitegrid", palette="muted")

    # 1. Series históricas agrupadas (Materias primas vs Equipos)
    fig, axes = plt.subplots(2, 1, figsize=(12, 6), sharex=True)
    for col, label, color in [("Price_X", "MP X", "#1f77b4"), ("Price_Y", "MP Y", "#ff7f0e"), ("Price_Z", "MP Z", "#2ca02c")]:
        axes[0].plot(daily_prices["Date"], daily_prices[col], label=label, color=color, linewidth=1.0)
    axes[0].set_title("Materias primas (X, Y, Z)")
    axes[0].legend(loc="upper left")

    for col, label, color in [("Price_Equipo1", "Equipo 1", "#d62728"), ("Price_Equipo2", "Equipo 2", "#9467bd")]:
        axes[1].plot(daily_prices["Date"], daily_prices[col], label=label, color=color, linewidth=1.0)
    axes[1].set_title("Equipos (Equipo 1 y Equipo 2)")
    axes[1].legend(loc="upper left")

    fig.suptitle("Evolución histórica de precios (2010-2023)")
    plt.tight_layout()
    fig.savefig(ASSETS_DIR / "series_tiempo.png", dpi=150)
    plt.close(fig)

    # 2. Mapa de calor de correlación (escala 0 a 1)
    corr_matrix = daily_prices[RAW_MATERIAL_COLS + EQUIPMENT_COLS].corr()
    fig, axis = plt.subplots(figsize=(6.8, 5.0))
    mask = np.triu(np.ones_like(corr_matrix, dtype=bool))
    sns.heatmap(corr_matrix, mask=mask, annot=True, fmt=".3f", cmap="coolwarm", vmin=0, vmax=1, center=0, ax=axis)
    axis.set_title("Correlación de Pearson (niveles)")
    plt.tight_layout()
    fig.savefig(ASSETS_DIR / "correlaciones.png", dpi=150)
    plt.close(fig)

    # 3. Correlación móvil anual (252 días hábiles)
    fig, axes = plt.subplots(1, 2, figsize=(13, 4), sharey=True)
    for axis, equipment_col in zip(axes, EQUIPMENT_COLS):
        for material_col in RAW_MATERIAL_COLS:
            rolling_corr = daily_prices[material_col].rolling(252).corr(daily_prices[equipment_col])
            axis.plot(daily_prices["Date"], rolling_corr, label=material_col.replace("Price_", "MP "))
        axis.axhline(0, color="gray", linestyle="--", linewidth=0.8)
        axis.set_title(f"Correlación móvil 252d — {equipment_col.replace('Price_', '')}")
        axis.legend()
    plt.tight_layout()
    fig.savefig(ASSETS_DIR / "estabilidad_252d.png", dpi=150)
    plt.close(fig)

    # 4. Pesos OLS completos (X, Y, Z) por equipo
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.6))
    for axis, equipment_col in zip(axes, EQUIPMENT_COLS):
        model = ols_models[equipment_col]
        model.params[RAW_MATERIAL_COLS].plot(kind="bar", ax=axis, color=["#1f77b4", "#ff7f0e", "#2ca02c"])
        axis.set_title(f"Pesos OLS — {equipment_col.replace('Price_', '')} (R²_adj={model.rsquared_adj:.4f})")
        axis.set_ylabel("Coeficiente")
        axis.tick_params(axis="x", rotation=0)
    plt.tight_layout()
    fig.savefig(ASSETS_DIR / "pesos_ols.png", dpi=150)
    plt.close(fig)

    logger.info("Gráficas EDA y selección guardadas en %s", ASSETS_DIR)


def fit_and_save_statistical_summary(daily_prices: pd.DataFrame) -> tuple[dict, dict]:
    """Ejecuta VIF, cointegración y OLS, y guarda los resultados en output/modelo_coeficientes.json."""
    design_full = sm.add_constant(daily_prices[RAW_MATERIAL_COLS])
    vif_by_material = {
        col: round(float(variance_inflation_factor(design_full.values, idx + 1)), 2)
        for idx, col in enumerate(RAW_MATERIAL_COLS)
    }

    ols_full_models: dict = {}
    summary_payload: dict = {"vif": vif_by_material, "equipos": {}}

    for name, target in [("Equipo1", "Price_Equipo1"), ("Equipo2", "Price_Equipo2")]:
        full_model = sm.OLS(daily_prices[target], design_full).fit()
        ols_full_models[target] = full_model

        selected_cols = SELECTED_VARIABLES[target]
        selected_model = sm.OLS(daily_prices[target], sm.add_constant(daily_prices[selected_cols])).fit()
        coint_pvalues = {
            col: round(float(coint(daily_prices[target], daily_prices[col])[1]), 4)
            for col in RAW_MATERIAL_COLS
        }

        summary_payload["equipos"][name] = {
            "variables": selected_cols,
            "coeficientes": {k: round(float(v), 4) for k, v in selected_model.params.items()},
            "p_values_completo": {k: round(float(v), 4) for k, v in full_model.pvalues.items()},
            "r2": round(float(selected_model.rsquared), 4),
            "r2_adj": round(float(selected_model.rsquared_adj), 4),
            "rmse_diario": round(float(np.sqrt(selected_model.mse_resid)), 4),
            "cointegracion_p": coint_pvalues,
        }
        logger.info(
            "%s -> R²_adj=%.4f | RMSE diario=%.2f | Vars=%s",
            name,
            selected_model.rsquared_adj,
            np.sqrt(selected_model.mse_resid),
            selected_cols,
        )

    with open(MODELO_PATH, "w", encoding="utf-8") as file:
        json.dump(summary_payload, file, indent=2, ensure_ascii=False)
    logger.info("Resumen estadístico guardado en %s", MODELO_PATH)
    return summary_payload, ols_full_models


def main() -> None:
    """Ejecuta carga, validación estadística, OLS y exportación de gráficas."""
    load_raw_sources()
    daily_prices = load_historical_prices()
    _, ols_full_models = fit_and_save_statistical_summary(daily_prices)
    save_eda_and_selection_charts(daily_prices, ols_full_models)


if __name__ == "__main__":
    main()
