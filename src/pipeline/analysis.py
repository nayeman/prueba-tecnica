"""
src/pipeline/analysis.py — Entregable 1: Carga, EDA y Regresión OLS
=====================================================================
Carga y valida los datos, genera visualizaciones (series, correlación, scatter),
ajusta los modelos OLS por equipo y guarda los coeficientes en JSON.

Ejecutar:
    uv run python -m src.pipeline.analysis
"""

import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import seaborn as sns
import statsmodels.api as sm
from plotly.subplots import make_subplots

from src.config import DATOS_DIR, MODELO_PATH, OUTPUT_DIR, get_logger

logger = get_logger(__name__)

VARIABLES_SIGNIFICATIVAS: dict[str, list[str]] = {
    "Price_Equipo1": ["Price_X", "Price_Y"],  # Price_Z descartada (p > 0.05)
    "Price_Equipo2": ["Price_X", "Price_Y", "Price_Z"],
}


def cargar_fuentes_individuales() -> dict[str, pd.DataFrame]:
    """Carga X.csv, Y.csv y Z.csv tratando sus formatos particulares."""
    df_x = pd.read_csv(DATOS_DIR / "X.csv")
    df_x["Date"] = pd.to_datetime(df_x["Date"])
    df_x = df_x.rename(columns={"Price": "Price_X"}).sort_values("Date").reset_index(drop=True)

    # Y.csv tiene BOM UTF-8, separador ';', decimal ',' y fecha D/M/YYYY
    df_y = pd.read_csv(DATOS_DIR / "Y.csv", sep=";", encoding="utf-8-sig", decimal=",")
    df_y.columns = df_y.columns.str.strip()
    df_y["Date"] = pd.to_datetime(df_y["Date"], dayfirst=True)
    df_y = df_y.rename(columns={"Price": "Price_Y"}).sort_values("Date").reset_index(drop=True)

    # Z.csv tiene las columnas invertidas (Price, Date)
    df_z = pd.read_csv(DATOS_DIR / "Z.csv")
    df_z["Date"] = pd.to_datetime(df_z["Date"])
    df_z = df_z.rename(columns={"Price": "Price_Z"})[["Date", "Price_Z"]].sort_values("Date").reset_index(drop=True)

    return {"X": df_x, "Y": df_y, "Z": df_z}


def cargar_historico() -> pd.DataFrame:
    """Carga historico_equipos.csv ordenado por fecha."""
    df = pd.read_csv(DATOS_DIR / "historico_equipos.csv")
    df["Date"] = pd.to_datetime(df["Date"])
    df = df.sort_values("Date").reset_index(drop=True)
    logger.info("Histórico cargado: %d filas (%s -> %s)", len(df), df["Date"].min().date(), df["Date"].max().date())
    return df


def generar_graficas_eda(df: pd.DataFrame) -> None:
    """Genera series de tiempo (HTML), matriz de correlación (PNG) y scatter plots (PNG)."""
    fig = make_subplots(
        rows=2, cols=1, shared_xaxes=True,
        subplot_titles=("Materias Primas (X, Y, Z)", "Equipos (Equipo 1 y Equipo 2)"),
        vertical_spacing=0.1,
    )
    for col, color in [("Price_X", "#1f77b4"), ("Price_Y", "#ff7f0e"), ("Price_Z", "#2ca02c")]:
        fig.add_trace(go.Scatter(x=df["Date"], y=df[col], name=col.replace("Price_", "MP "), line=dict(color=color, width=1)), row=1, col=1)
    for col, color in [("Price_Equipo1", "#d62728"), ("Price_Equipo2", "#9467bd")]:
        fig.add_trace(go.Scatter(x=df["Date"], y=df[col], name=col.replace("Price_", ""), line=dict(color=color, dash="dash")), row=2, col=1)
    fig.update_layout(title="Series de Precios Históricos (2010-2023)", height=600, hovermode="x unified")
    fig.write_html(str(OUTPUT_DIR / "series_tiempo.html"))

    cols = ["Price_X", "Price_Y", "Price_Z", "Price_Equipo1", "Price_Equipo2"]
    corr = df[cols].corr()
    fig_corr, ax = plt.subplots(figsize=(8, 6))
    sns.heatmap(corr, annot=True, fmt=".3f", cmap="coolwarm", center=0, square=True, linewidths=0.5, ax=ax)
    ax.set_title("Matriz de Correlación de Pearson", fontsize=13, pad=10)
    plt.tight_layout()
    fig_corr.savefig(str(OUTPUT_DIR / "correlaciones.png"), dpi=150)
    plt.close(fig_corr)

    fig_sc, axes = plt.subplots(2, 3, figsize=(15, 9))
    for i, equipo in enumerate(["Price_Equipo1", "Price_Equipo2"]):
        for j, mp in enumerate(["Price_X", "Price_Y", "Price_Z"]):
            ax = axes[i][j]
            r = corr.loc[mp, equipo]
            ax.scatter(df[mp], df[equipo], alpha=0.2, s=4, color="#4C72B0")
            ax.set_xlabel(mp.replace("Price_", "MP "))
            ax.set_ylabel(equipo.replace("Price_", ""))
            ax.set_title(f"r = {r:.3f}")
    fig_sc.suptitle("Dispersión: Materias Primas vs Equipos", fontsize=14)
    plt.tight_layout()
    fig_sc.savefig(str(OUTPUT_DIR / "scatter_relaciones.png"), dpi=150)
    plt.close(fig_sc)
    logger.info("Gráficas EDA guardadas en %s", OUTPUT_DIR)


def ajustar_y_guardar_modelos(df: pd.DataFrame) -> dict:
    """
    1) Corre OLS completo (X, Y, Z) para detectar ruido.
    2) Ajusta modelos finales con variables significativas y guarda JSON + gráficas.
    """
    X_full = sm.add_constant(df[["Price_X", "Price_Y", "Price_Z"]])
    for target in ["Price_Equipo1", "Price_Equipo2"]:
        m_full = sm.OLS(df[target], X_full).fit()
        logger.info("=== OLS completo %s | R²=%.4f ===", target, m_full.rsquared)
        for var in m_full.params.index:
            tag = "RELEVANTE" if m_full.pvalues[var] < 0.05 else "RUIDO"
            logger.info("  %-15s beta=%.4f  p=%.4f  [%s]", var, m_full.params[var], m_full.pvalues[var], tag)

    coefs: dict = {}
    for nombre, target in [("Equipo1", "Price_Equipo1"), ("Equipo2", "Price_Equipo2")]:
        vars_sig = VARIABLES_SIGNIFICATIVAS[target]
        m = sm.OLS(df[target], sm.add_constant(df[vars_sig])).fit()
        rmse = round(float(np.sqrt(m.mse_resid)), 4)
        coefs[nombre] = {
            "variables": vars_sig,
            "coeficientes": m.params.to_dict(),
            "r2": round(float(m.rsquared), 4),
            "rmse": rmse,
        }

        fig, ax = plt.subplots(figsize=(12, 4))
        ax.plot(df["Date"], df[target], label="Real", color="#2196F3", linewidth=1)
        ax.plot(df["Date"], m.fittedvalues, label="Predicho (OLS)", color="#FF5722", linewidth=1, linestyle="--")
        ax.set_title(f"Real vs Predicho — {nombre} (R² = {m.rsquared:.4f}, RMSE = {rmse:.2f})")
        ax.set_xlabel("Fecha")
        ax.set_ylabel("Precio")
        ax.legend()
        plt.tight_layout()
        fig.savefig(str(OUTPUT_DIR / f"real_vs_predicho_{nombre.lower()}.png"), dpi=150)
        plt.close(fig)

    with open(MODELO_PATH, "w") as f:
        json.dump(coefs, f, indent=2)
    logger.info("Coeficientes guardados en %s", MODELO_PATH)
    return coefs


def main() -> None:
    """Ejecuta el pipeline completo de EDA y modelado OLS."""
    cargar_fuentes_individuales()
    df = cargar_historico()
    generar_graficas_eda(df)
    ajustar_y_guardar_modelos(df)
    logger.info("Análisis y modelos completados.")


if __name__ == "__main__":
    main()
