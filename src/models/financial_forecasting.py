"""
FinGuard India 360 — Official RBI Financial Forecasting Intelligence.

Forecasts official RBI time-series:
  1. Monthly UPI Volume (lakh) — 36 months
  2. Monthly UPI Value (INR crore) — 36 months
  3. Monthly CPFIR Domestic Payment Fraud Volume (lakh) — 51 months
  4. Monthly CPFIR Domestic Payment Fraud Value (INR crore) — 51 months
  5. Annual Scheduled Commercial Banks Gross NPA Ratio (%) — 12 financial years

Compares Naive Baseline, 3-Period Moving Average, Holt/ETS Exponential Smoothing,
and ARIMA/SARIMA using rolling-origin backtesting (MAE, RMSE).
Strictly separates historical observations from future predictions and emits
80% and 95% uncertainty intervals.
"""
from __future__ import annotations

import json
import math
import warnings
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.seasonal import seasonal_decompose

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "data" / "processed" / "finguard_india.duckdb"
OUT_JSON = ROOT / "reports" / "financial_forecasting_results.json"
OUT_CSV = ROOT / "data" / "exports" / "financial_forecasts.csv"


def next_months(last_month: str, steps: int) -> list[str]:
    y, m = int(last_month[:4]), int(last_month[5:7])
    out = []
    for _ in range(steps):
        m += 1
        if m > 12:
            m = 1
            y += 1
        out.append(f"{y:04d}-{m:02d}")
    return out


def next_fys(last_fy: str, steps: int) -> list[str]:
    y = int(last_fy.split("-")[0])
    return [f"{y + i}-{str(y + i + 1)[-2:]}" for i in range(1, steps + 1)]


def predict_model(series: np.ndarray, model_name: str, steps: int, is_monthly: bool) -> np.ndarray:
    s = np.asarray(series, dtype=float)
    if model_name == "Naive":
        return np.repeat(s[-1], steps)
    if model_name == "Moving Average (3)":
        w = min(3, len(s))
        return np.repeat(float(np.mean(s[-w:])), steps)
    if model_name == "Exponential Smoothing":
        try:
            if is_monthly and len(s) >= 24:
                fit = ExponentialSmoothing(s, trend="add", seasonal="add", seasonal_periods=12, damped_trend=True).fit(optimized=True)
            else:
                fit = ExponentialSmoothing(s, trend="add", damped_trend=True).fit(optimized=True)
            return np.asarray(fit.forecast(steps), dtype=float)
        except Exception:
            fit = ExponentialSmoothing(s, trend="add").fit(optimized=True)
            return np.asarray(fit.forecast(steps), dtype=float)
    if model_name == "ARIMA":
        fit = ARIMA(s, order=(1, 1, 1)).fit()
        return np.asarray(fit.forecast(steps), dtype=float)
    if model_name == "SARIMA":
        fit = ARIMA(s, order=(1, 1, 0), seasonal_order=(1, 0, 0, 12)).fit()
        return np.asarray(fit.forecast(steps), dtype=float)
    raise ValueError(model_name)


def forecast_series(
    key: str,
    title: str,
    unit: str,
    periods: list[str],
    values: np.ndarray,
    horizon: int,
    is_monthly: bool,
    non_negative: bool = True,
) -> dict[str, Any]:
    y = np.asarray(values, dtype=float)
    candidate_models = ["Naive", "Moving Average (3)", "Exponential Smoothing", "ARIMA"]
    if is_monthly and len(y) >= 30:
        candidate_models.append("SARIMA")

    # Rolling-origin 1-step-ahead backtesting over last k observations
    bt_steps = 6 if is_monthly else 3
    start_idx = max(len(y) - bt_steps, 4)

    backtest_summary: list[dict[str, Any]] = []
    residuals_by_model: dict[str, list[float]] = {}

    for m_name in candidate_models:
        errs = []
        ok = True
        for t in range(start_idx, len(y)):
            try:
                pred = float(predict_model(y[:t], m_name, 1, is_monthly)[0])
                if not math.isfinite(pred):
                    ok = False
                    break
                errs.append(y[t] - pred)
            except Exception:
                ok = False
                break
        if ok and len(errs) == (len(y) - start_idx):
            arr = np.asarray(errs, dtype=float)
            mae = float(np.mean(np.abs(arr)))
            rmse = float(np.sqrt(np.mean(arr ** 2)))
            mape = float(np.mean(np.abs(arr) / np.maximum(np.abs(y[start_idx:]), 1e-6)) * 100.0)
            backtest_summary.append({
                "model": m_name,
                "backtest_windows": len(arr),
                "mae": round(mae, 4),
                "rmse": round(rmse, 4),
                "mape_pct": round(mape, 2),
            })
            residuals_by_model[m_name] = errs

    best = min(backtest_summary, key=lambda r: r["rmse"])
    best_model = best["model"]
    bt_rmse = max(best["rmse"], float(np.std(y)) * 0.05)

    # Fit on full history for future forecast
    raw_fc = predict_model(y, best_model, horizon, is_monthly)
    future_periods = next_months(periods[-1], horizon) if is_monthly else next_fys(periods[-1], horizon)

    forecast_rows = []
    for h_idx, (p, val) in enumerate(zip(future_periods, raw_fc), start=1):
        # Uncertainty widens with sqrt(horizon)
        sigma = bt_rmse * math.sqrt(h_idx)
        lo80, hi80 = val - 1.2816 * sigma, val + 1.2816 * sigma
        lo95, hi95 = val - 1.96 * sigma, val + 1.96 * sigma
        if non_negative:
            val = max(0.0, val)
            lo80 = max(0.0, lo80)
            lo95 = max(0.0, lo95)
        forecast_rows.append({
            "period": p,
            "forecast": round(float(val), 3),
            "lower_80": round(float(lo80), 3),
            "upper_80": round(float(hi80), 3),
            "lower_95": round(float(lo95), 3),
            "upper_95": round(float(hi95), 3),
            "is_forecast": True,
        })

    # Optional additive seasonal decomposition for monthly series >= 24 months
    decomp_info = None
    if is_monthly and len(y) >= 24:
        try:
            dec = seasonal_decompose(y, model="additive", period=12)
            decomp_info = {
                "period": 12,
                "seasonal_strength_std": round(float(np.nanstd(dec.seasonal)), 3),
                "trend_direction": "upward" if float(np.nanmean(dec.trend[-6:])) > float(np.nanmean(dec.trend[:6])) else "downward",
            }
        except Exception:
            decomp_info = None

    history_rows = [
        {"period": p, "actual": round(float(v), 3), "is_forecast": False}
        for p, v in zip(periods, y)
    ]

    print(f"  [{key:28s}] best={best_model:21s} | RMSE={best['rmse']:.3f} | MAE={best['mae']:.3f} | MAPE={best['mape_pct']:.2f}%")
    return {
        "series_key": key,
        "title": title,
        "unit": unit,
        "frequency": "monthly" if is_monthly else "annual_fy",
        "data_type": "official_rbi",
        "observations": int(len(y)),
        "horizon": horizon,
        "best_model": best_model,
        "backtest_comparison": backtest_summary,
        "decomposition": decomp_info,
        "history": history_rows,
        "forecast": forecast_rows,
    }


def run_forecasting() -> dict[str, Any]:
    con = duckdb.connect(str(DB_PATH), read_only=True)

    df_upi = con.execute("""
        SELECT month, volume_lakh, value_inr_crore
        FROM official.rbi_payment_system_monthly_latest
        WHERE payment_system = 'UPI'
        ORDER BY month
    """).fetchdf()

    df_cpfir = con.execute("""
        SELECT month, fraud_volume_lakh, fraud_value_inr_crore
        FROM official.rbi_domestic_payment_fraud_monthly
        ORDER BY month
    """).fetchdf()

    df_npa = con.execute("""
        SELECT financial_year, gross_npa_pct_gross_advances
        FROM official.rbi_npa_and_advances_by_bank_group
        WHERE bank_group = 'Scheduled Commercial Banks'
        ORDER BY fy_start_year
    """).fetchdf()

    con.close()

    print("=== Running Official RBI Financial Forecasting & Rolling Backtests ===")
    series_results = [
        forecast_series("upi_volume_lakh", "Official RBI UPI Monthly Volume", "lakh transactions", df_upi["month"].tolist(), df_upi["volume_lakh"].to_numpy(), horizon=6, is_monthly=True),
        forecast_series("upi_value_crore", "Official RBI UPI Monthly Value", "INR crore", df_upi["month"].tolist(), df_upi["value_inr_crore"].to_numpy(), horizon=6, is_monthly=True),
        forecast_series("cpfir_fraud_volume_lakh", "Official RBI CPFIR Domestic Payment Fraud Volume", "lakh cases", df_cpfir["month"].tolist(), df_cpfir["fraud_volume_lakh"].to_numpy(), horizon=6, is_monthly=True),
        forecast_series("cpfir_fraud_value_crore", "Official RBI CPFIR Domestic Payment Fraud Value", "INR crore", df_cpfir["month"].tolist(), df_cpfir["fraud_value_inr_crore"].to_numpy(), horizon=6, is_monthly=True),
        forecast_series("scb_gross_npa_pct", "Official RBI Scheduled Commercial Banks Gross NPA Ratio", "% of gross advances", df_npa["financial_year"].tolist(), df_npa["gross_npa_pct_gross_advances"].to_numpy(), horizon=2, is_monthly=False),
    ]

    payload = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "disclaimer": (
            "Forecasts are generated from official RBI historical series using rolling-origin backtesting. "
            "Predicted values and uncertainty intervals are strictly separated from historical observations "
            "and must not be treated as official RBI projections."
        ),
        "series": {s["series_key"]: s for s in series_results},
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    # Flat CSV export for Power BI
    flat_rows = []
    for s in series_results:
        for h in s["history"]:
            flat_rows.append({
                "series_key": s["series_key"],
                "title": s["title"],
                "unit": s["unit"],
                "period": h["period"],
                "record_type": "Actual",
                "value": h["actual"],
                "lower_80": None,
                "upper_80": None,
                "lower_95": None,
                "upper_95": None,
                "model": s["best_model"],
            })
        for f in s["forecast"]:
            flat_rows.append({
                "series_key": s["series_key"],
                "title": s["title"],
                "unit": s["unit"],
                "period": f["period"],
                "record_type": "Forecast",
                "value": f["forecast"],
                "lower_80": f["lower_80"],
                "upper_80": f["upper_80"],
                "lower_95": f["lower_95"],
                "upper_95": f["upper_95"],
                "model": s["best_model"],
            })
    pd.DataFrame(flat_rows).to_csv(OUT_CSV, index=False)
    print(f"Forecasting complete: {len(series_results)} series exported to {OUT_JSON.name} & {OUT_CSV.name}")
    return payload


if __name__ == "__main__":
    run_forecasting()
