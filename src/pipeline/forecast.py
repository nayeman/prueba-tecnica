"""
src/pipeline/forecast.py — Backtesting y Proyección Mensual a 6 Meses
======================================================================
Alineado a notebooks/03-modelos-predictivos.ipynb:
  1. Agrega los precios diarios a promedios mensuales.
  2. Evalúa Regresión Lineal, Random Forest y SARIMAX en backtesting de 12 meses.
  3. Proyecta X, Y, Z 6 meses con Suavizamiento Exponencial amortiguado (sin fuga de datos).
  4. Reentrena Regresión Lineal completa y propaga incertidumbre al 80% y 95%.

Uso:
    uv run python -m src.pipeline.forecast
"""

import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_absolute_percentage_error, root_mean_squared_error
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.statespace.sarimax import SARIMAX

from src.config import ASSETS_DIR, BACKTEST_PATH, FORECAST_PATH, get_logger
from src.pipeline.analysis import RAW_MATERIAL_COLS, SELECTED_VARIABLES, load_historical_prices

logger = get_logger(__name__)

TEST_MONTHS = 12
FORECAST_MONTHS = 6
Z_80 = 1.2816
Z_95 = 1.96


def run_backtesting(monthly_prices: pd.DataFrame) -> list[dict]:
    """Compara Regresión Lineal, Random Forest y SARIMAX sobre los últimos 12 meses."""
    train_prices = monthly_prices.iloc[:-TEST_MONTHS]
    test_prices = monthly_prices.iloc[-TEST_MONTHS:]

    metric_rows: list[dict] = []
    fig, axes = plt.subplots(1, 2, figsize=(13, 4))

    for axis, (equipment_col, feature_cols) in zip(axes, SELECTED_VARIABLES.items()):
        x_train, y_train = train_prices[feature_cols], train_prices[equipment_col]
        x_test, y_test = test_prices[feature_cols], test_prices[equipment_col]

        lr_model = LinearRegression().fit(x_train, y_train)
        rf_model = RandomForestRegressor(n_estimators=200, random_state=42).fit(x_train, y_train)
        sarimax_fit = SARIMAX(
            y_train,
            exog=x_train,
            order=(1, 1, 1),
            enforce_stationarity=False,
            enforce_invertibility=False,
        ).fit(disp=False, maxiter=200)

        models_preds = {
            "Regresión Lineal": (lr_model.predict(x_train), lr_model.predict(x_test)),
            "Random Forest": (rf_model.predict(x_train), rf_model.predict(x_test)),
            "SARIMAX": (
                sarimax_fit.fittedvalues.to_numpy(),
                sarimax_fit.forecast(steps=len(x_test), exog=x_test).to_numpy(),
            ),
        }

        axis.plot(y_test.index, y_test, label="Real", color="black", linewidth=2)
        for model_name, (y_train_pred, y_test_pred) in models_preds.items():
            metric_rows.append({
                "equipo": equipment_col.replace("Price_", ""),
                "modelo": model_name,
                "mape_train_pct": round(float(mean_absolute_percentage_error(y_train, y_train_pred) * 100), 2),
                "mape_test_pct": round(float(mean_absolute_percentage_error(y_test, y_test_pred) * 100), 2),
                "mae_test": round(float(mean_absolute_error(y_test, y_test_pred)), 2),
                "rmse_test": round(float(root_mean_squared_error(y_test, y_test_pred)), 2),
            })
            axis.plot(y_test.index, y_test_pred, label=model_name, linestyle="--")

        axis.set_title(f"Backtesting 12m — {equipment_col.replace('Price_', '')}")
        axis.tick_params(axis="x", rotation=45)
        axis.legend()

    plt.tight_layout()
    fig.savefig(ASSETS_DIR / "backtesting_12m.png", dpi=150)
    plt.close(fig)

    with open(BACKTEST_PATH, "w", encoding="utf-8") as file:
        json.dump(metric_rows, file, indent=2, ensure_ascii=False)
    logger.info("Métricas de backtesting guardadas en %s", BACKTEST_PATH)
    return metric_rows


def forecast_materials(monthly_prices: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, np.ndarray]]:
    """Proyecta X, Y y Z a 6 meses con Suavizamiento Exponencial amortiguado."""
    future_index = pd.date_range(
        monthly_prices.index[-1] + pd.offsets.MonthEnd(1),
        periods=FORECAST_MONTHS,
        freq="ME",
    )
    mp_forecasts = pd.DataFrame(index=future_index)
    mp_horizon_std: dict[str, np.ndarray] = {}

    for material_col in RAW_MATERIAL_COLS:
        ets_fit = ExponentialSmoothing(monthly_prices[material_col], trend="add", damped_trend=True).fit()
        mp_forecasts[material_col] = ets_fit.forecast(FORECAST_MONTHS).to_numpy()
        resid_std = float(np.std(monthly_prices[material_col] - ets_fit.fittedvalues))
        mp_horizon_std[material_col] = resid_std * np.sqrt(np.arange(1, FORECAST_MONTHS + 1))

    return mp_forecasts, mp_horizon_std


def project_equipment_costs(
    monthly_prices: pd.DataFrame,
    mp_forecasts: pd.DataFrame,
    mp_horizon_std: dict[str, np.ndarray],
) -> pd.DataFrame:
    """Reentrena Regresión Lineal completa, propaga incertidumbre (80%/95%) y guarda CSV + gráfica."""
    output_df = pd.DataFrame({"Date": mp_forecasts.index.strftime("%Y-%m-%d")})
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.2))

    for axis, (equipment_col, feature_cols) in zip(axes, SELECTED_VARIABLES.items()):
        eq_name = equipment_col.replace("Price_", "")
        full_model = LinearRegression().fit(monthly_prices[feature_cols], monthly_prices[equipment_col])
        point_forecast = full_model.predict(mp_forecasts[feature_cols])

        model_std = float(np.std(monthly_prices[equipment_col] - full_model.predict(monthly_prices[feature_cols])))
        propagated_var = sum((coef * mp_horizon_std[col]) ** 2 for coef, col in zip(full_model.coef_, feature_cols))
        total_std = np.sqrt(model_std**2 + propagated_var)

        output_df[f"{eq_name}_mean"] = point_forecast
        output_df[f"{eq_name}_lower_80"] = point_forecast - Z_80 * total_std
        output_df[f"{eq_name}_upper_80"] = point_forecast + Z_80 * total_std
        output_df[f"{eq_name}_lower_95"] = point_forecast - Z_95 * total_std
        output_df[f"{eq_name}_upper_95"] = point_forecast + Z_95 * total_std

        recent_history = monthly_prices[equipment_col].iloc[-24:]
        axis.plot(recent_history.index, recent_history.values, label="Histórico (24m)", color="steelblue")
        axis.plot(mp_forecasts.index, point_forecast, label="Pronóstico (6m)", color="crimson", marker="o", markersize=4)
        axis.fill_between(
            mp_forecasts.index,
            output_df[f"{eq_name}_lower_95"],
            output_df[f"{eq_name}_upper_95"],
            color="crimson",
            alpha=0.18,
            label="IP 95%",
        )
        axis.set_title(f"Proyección 6m — {eq_name}")
        axis.tick_params(axis="x", rotation=45)
        axis.legend()

    plt.tight_layout()
    fig.savefig(ASSETS_DIR / "proyeccion_6m.png", dpi=150)
    plt.close(fig)

    output_df.round(2).to_csv(FORECAST_PATH, index=False)
    logger.info("Pronóstico guardado en %s y gráfica en %s", FORECAST_PATH, ASSETS_DIR / "proyeccion_6m.png")
    return output_df


def main() -> None:
    """Ejecuta backtesting, pronóstico de insumos y proyección de equipos a 6 meses."""
    daily_prices = load_historical_prices()
    monthly_prices = daily_prices.set_index("Date").resample("ME").mean()

    run_backtesting(monthly_prices)
    mp_forecasts, mp_horizon_std = forecast_materials(monthly_prices)
    project_equipment_costs(monthly_prices, mp_forecasts, mp_horizon_std)


if __name__ == "__main__":
    main()
