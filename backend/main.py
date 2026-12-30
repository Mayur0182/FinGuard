"""
FinGuard India 360 — FastAPI Backend Server.

Serves verified Official RBI/Parliament analytics and explicitly labeled Synthetic
Indian transaction analytics, live ML fraud scoring via saved joblib pipelines,
SHAP explainability, customer segmentation, RBI time-series forecasting,
62 verified SQL queries, statistical research, and CSV report exports.
"""
from __future__ import annotations

import io
import json
import math
from pathlib import Path
from typing import Any, Literal

import duckdb
import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "processed" / "finguard_india.duckdb"
REPORTS_DIR = ROOT / "reports"
MODELS_DIR = ROOT / "models"
FRONTEND_DIST = ROOT / "frontend" / "dist"

app = FastAPI(
    title="FinGuard India 360 API",
    description=(
        "Enterprise Banking Fraud, Credit Risk, Digital Payments & Customer Intelligence API for India. "
        "Strictly separates Official RBI/Parliament statistics from Synthetic Kaggle CC0 transaction datasets."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_db() -> duckdb.DuckDBPyConnection:
    return duckdb.connect(str(DB_PATH), read_only=True)


def load_json_report(filename: str) -> Any:
    path = REPORTS_DIR / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"Report {filename} not found.")
    return json.loads(path.read_text(encoding="utf-8"))


# Cache loaded ML pipelines lazily
_PIPELINE_CACHE: dict[str, dict[str, Any]] = {}


def get_pipeline_bundle(dataset_key: str) -> dict[str, Any]:
    if dataset_key not in _PIPELINE_CACHE:
        path = MODELS_DIR / f"{dataset_key}_best_pipeline.joblib"
        if not path.exists():
            raise HTTPException(status_code=404, detail=f"Model artifact for {dataset_key} not found.")
        _PIPELINE_CACHE[dataset_key] = joblib.load(path)
    return _PIPELINE_CACHE[dataset_key]


def risk_category(prob: float) -> str:
    if prob >= 0.75:
        return "Critical"
    if prob >= 0.45:
        return "High"
    if prob >= 0.20:
        return "Moderate"
    return "Low"


def df_to_records(df: pd.DataFrame) -> list[dict[str, Any]]:
    return json.loads(df.to_json(orient="records"))


# ===================== PYDANTIC SCHEMAS =====================
class ExpectedLossRequest(BaseModel):
    pd_pct: float = Field(..., ge=0.0, le=100.0, description="Hypothetical Probability of Default (%)")
    lgd_pct: float = Field(..., ge=0.0, le=100.0, description="Hypothetical Loss Given Default (%)")
    ead_inr_crore: float = Field(..., ge=0.0, description="Hypothetical Exposure at Default (INR Crore)")


class BankingFraudPredictRequest(BaseModel):
    transaction_amount: float = Field(..., ge=0.0)
    account_balance: float = Field(..., ge=0.0)
    credit_score: int = Field(720, ge=300, le=900)
    has_loan: int = Field(0, ge=0, le=1)
    emi_amount: float = Field(0.0, ge=0.0)
    transaction_hour: int = Field(14, ge=0, le=23)
    is_weekend: int = Field(0, ge=0, le=1)
    account_type: str = "Savings"
    transaction_type: str = "UPI"
    transaction_direction: str = "Debit"
    merchant_category: str = "Retail"
    state: str = "Maharashtra"
    channel: str = "Mobile_App"
    kyc_status: str = "Verified"
    threshold: float = Field(0.50, ge=0.01, le=0.99)


class UpiFraudPredictRequest(BaseModel):
    amount_inr: float = Field(..., ge=1.0)
    hour_of_day: int = Field(14, ge=0, le=23)
    is_weekend: int = Field(0, ge=0, le=1)
    transaction_type: str = "P2P"
    merchant_category: str = "Grocery"
    sender_age_group: str = "26-35"
    receiver_age_group: str = "26-35"
    sender_state: str = "Maharashtra"
    sender_bank: str = "SBI"
    receiver_bank: str = "HDFC"
    device_type: str = "Android"
    network_type: str = "4G"
    threshold: float = Field(0.50, ge=0.01, le=0.99)


# ===================== CORE ENDPOINTS =====================
@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "platform": "FinGuard India 360",
        "duckdb_ready": DB_PATH.exists(),
        "models_ready": (MODELS_DIR / "model_registry.json").exists(),
        "data_separation": "strict_official_vs_synthetic",
    }


@app.get("/api/datasets")
def get_datasets() -> dict[str, Any]:
    dq = load_json_report("data_quality_report.json")
    return {
        "official_count": dq["official_dataset_count"],
        "synthetic_count": dq["synthetic_dataset_count"],
        "total_official_rows": dq["total_official_rows"],
        "total_synthetic_rows": dq["total_synthetic_rows"],
        "all_checksums_verified": dq["all_checksums_verified"],
        "datasets": dq["datasets"],
    }


@app.get("/api/data-quality")
def get_data_quality() -> dict[str, Any]:
    return load_json_report("data_quality_report.json")


@app.get("/api/executive/overview")
def get_executive_overview(
    fy: str = Query("2024-25", description="Indian Financial Year for official fraud & NPA KPIs"),
    bank_group: str = Query("Scheduled Commercial Banks", description="Bank group for NPA KPIs"),
) -> dict[str, Any]:
    con = get_db()
    try:
        banks_analyzed = int(
            con.execute("SELECT COUNT(DISTINCT bank_name_as_reported) FROM official.parliament_bankwise_reported_fraud").fetchone()[0]
        )

        # Bank-wise Parliament fraud for selected FY (and previous FY for YoY)
        parl_by_fy = con.execute("""
            SELECT financial_year, SUM(fraud_count) AS cases, ROUND(SUM(amount_involved_inr_crore), 2) AS amount_cr
            FROM official.parliament_bankwise_reported_fraud
            GROUP BY financial_year ORDER BY financial_year
        """).fetchdf()

        # Historical RBI fraud totals (full years)
        op_totals = con.execute("""
            SELECT financial_year, fraud_count, amount_involved_inr_crore, is_full_year
            FROM official.rbi_fraud_by_operation_2004_2025
            WHERE is_total_row = TRUE
            ORDER BY fy_start_year
        """).fetchdf()

        sel_fraud_row = op_totals[op_totals["financial_year"] == fy]
        if len(sel_fraud_row) == 0:
            sel_fraud_row = op_totals[op_totals["is_full_year"] == 1].tail(1)
        sel_fy_used = str(sel_fraud_row.iloc[0]["financial_year"])
        fraud_cases = float(sel_fraud_row.iloc[0]["fraud_count"])
        fraud_amount_cr = float(sel_fraud_row.iloc[0]["amount_involved_inr_crore"])

        # YoY growth vs prior full year
        idx_list = op_totals.index[op_totals["financial_year"] == sel_fy_used].tolist()
        yoy_fraud_amt_pct = None
        yoy_fraud_cnt_pct = None
        if idx_list and idx_list[0] > 0:
            prev_row = op_totals.iloc[idx_list[0] - 1]
            if pd.notna(prev_row["amount_involved_inr_crore"]) and prev_row["amount_involved_inr_crore"] > 0:
                yoy_fraud_amt_pct = round((fraud_amount_cr - float(prev_row["amount_involved_inr_crore"])) / float(prev_row["amount_involved_inr_crore"]) * 100, 2)
            if pd.notna(prev_row["fraud_count"]) and prev_row["fraud_count"] > 0:
                yoy_fraud_cnt_pct = round((fraud_cases - float(prev_row["fraud_count"])) / float(prev_row["fraud_count"]) * 100, 2)

        # NPA & Advances for selected bank_group and FY
        npa_df = con.execute("""
            SELECT * FROM official.rbi_npa_and_advances_by_bank_group
            WHERE bank_group = ? ORDER BY fy_start_year
        """, [bank_group]).fetchdf()
        if len(npa_df) == 0:
            npa_df = con.execute("""
                SELECT * FROM official.rbi_npa_and_advances_by_bank_group
                WHERE bank_group = 'Scheduled Commercial Banks' ORDER BY fy_start_year
            """).fetchdf()
        npa_sel = npa_df[npa_df["financial_year"] == fy]
        if len(npa_sel) == 0:
            npa_sel = npa_df.tail(1)
        npa_row = npa_sel.iloc[0]

        # Recovery & Write-offs (FY 2024-25 Table IV.9 for SCBs)
        mov_scb = con.execute("""
            SELECT metric, value FROM official.rbi_npa_movement_writeoffs_recovery
            WHERE bank_group = 'SCBs' AND section = 'Gross NPAs'
        """).fetchdf()
        mov_map = dict(zip(mov_scb["metric"], mov_scb["value"]))

        # Latest month UPI official stats
        upi_monthly = con.execute("""
            SELECT month, volume_lakh, value_inr_crore, avg_txn_value_inr
            FROM official.rbi_payment_system_monthly_latest
            WHERE payment_system = 'UPI' ORDER BY month
        """).fetchdf()
        latest_upi = upi_monthly.iloc[-1]
        prev_yr_upi = upi_monthly.iloc[-13] if len(upi_monthly) >= 13 else upi_monthly.iloc[0]
        upi_yoy_val_pct = round((float(latest_upi["value_inr_crore"]) - float(prev_yr_upi["value_inr_crore"])) / float(prev_yr_upi["value_inr_crore"]) * 100, 2)
        upi_yoy_vol_pct = round((float(latest_upi["volume_lakh"]) - float(prev_yr_upi["volume_lakh"])) / float(prev_yr_upi["volume_lakh"]) * 100, 2)

        # Top 8 banks for executive comparison
        top_banks = con.execute("""
            SELECT bank_name_as_reported, source_annex,
                   SUM(fraud_count) AS total_cases,
                   ROUND(SUM(amount_involved_inr_crore), 2) AS total_amount_crore
            FROM official.parliament_bankwise_reported_fraud
            WHERE amount_involved_inr_crore IS NOT NULL
            GROUP BY bank_name_as_reported, source_annex
            ORDER BY total_amount_crore DESC LIMIT 8
        """).fetchdf()

        dq = load_json_report("data_quality_report.json")
        available_fys = sorted(npa_df["financial_year"].dropna().unique().tolist(), reverse=True)
        available_groups = [
            r[0] for r in con.execute("SELECT DISTINCT bank_group FROM official.rbi_npa_and_advances_by_bank_group ORDER BY bank_group").fetchall()
        ]

        insights = [
            f"Official RBI data shows {bank_group} Gross NPA ratio at {float(npa_row['gross_npa_pct_gross_advances']):.2f}% and Net NPA ratio at {float(npa_row['net_npa_pct_net_advances']):.2f}% in FY {npa_row['financial_year']} (provisional for FY 2024-25).",
            f"Scheduled Commercial Banks recovered INR {mov_map.get('i. Recovered', 0):,.0f} Cr and wrote off INR {mov_map.get('iii. Written-off', 0):,.0f} Cr of Gross NPAs during FY 2024-25 (RBI Table IV.9).",
            f"Official RBI UPI volume reached {float(latest_upi['volume_lakh']):,.2f} lakh transactions worth INR {float(latest_upi['value_inr_crore']):,.0f} Cr in {latest_upi['month']} (ATV INR {float(latest_upi['avg_txn_value_inr']):,.2f}; YoY value growth {upi_yoy_val_pct:+.1f}%).",
            f"Reported banking frauds (>= INR 1 lakh) totaled {int(fraud_cases):,} cases involving INR {fraud_amount_cr:,.0f} Cr in FY {sel_fy_used}. Amount involved is not actual net loss and includes reporting-date reclassifications.",
        ]

        return {
            "selected_fy": sel_fy_used,
            "selected_bank_group": str(npa_row["bank_group"]),
            "available_fys": available_fys,
            "available_bank_groups": available_groups,
            "data_type": "official_rbi_parliament",
            "kpis": {
                "banks_analyzed": banks_analyzed,
                "reported_fraud_cases": int(fraud_cases),
                "reported_fraud_amount_cr": round(fraud_amount_cr, 2),
                "yoy_fraud_amount_growth_pct": yoy_fraud_amt_pct,
                "yoy_fraud_count_growth_pct": yoy_fraud_cnt_pct,
                "gross_npa_cr": int(npa_row["gross_npa_inr_crore"]),
                "net_npa_cr": int(npa_row["net_npa_inr_crore"]),
                "gross_npa_ratio_pct": float(npa_row["gross_npa_pct_gross_advances"]),
                "net_npa_ratio_pct": float(npa_row["net_npa_pct_net_advances"]),
                "gross_advances_cr": int(npa_row["gross_advances_inr_crore"]),
                "provision_coverage_proxy_pct": float(npa_row["provision_coverage_proxy_pct"]),
                "scb_recovery_fy2425_cr": float(mov_map.get("i. Recovered", 0)),
                "scb_writeoffs_fy2425_cr": float(mov_map.get("iii. Written-off", 0)),
                "upi_latest_month": str(latest_upi["month"]),
                "upi_volume_lakh": round(float(latest_upi["volume_lakh"]), 2),
                "upi_value_cr": int(latest_upi["value_inr_crore"]),
                "upi_atv_inr": round(float(latest_upi["avg_txn_value_inr"]), 2),
                "upi_yoy_value_growth_pct": upi_yoy_val_pct,
                "upi_yoy_volume_growth_pct": upi_yoy_vol_pct,
                "checksums_verified": dq["all_checksums_verified"],
                "official_rows": dq["total_official_rows"],
                "synthetic_rows": dq["total_synthetic_rows"],
            },
            "charts": {
                "fraud_history": df_to_records(op_totals[op_totals["is_full_year"] == 1].tail(12)),
                "npa_trend": df_to_records(npa_df[["financial_year", "gross_npa_pct_gross_advances", "net_npa_pct_net_advances", "gross_advances_inr_crore"]]),
                "upi_monthly_trend": df_to_records(upi_monthly.tail(18)),
                "top_banks_fraud": df_to_records(top_banks),
                "parliament_by_fy": df_to_records(parl_by_fy),
            },
            "insights": insights,
        }
    finally:
        con.close()


@app.get("/api/banking/fraud")
def get_banking_fraud(
    fy: str = Query("ALL"),
    annex: str = Query("ALL"),
    search: str = Query(""),
) -> dict[str, Any]:
    con = get_db()
    try:
        where = ["1=1"]
        params: list[Any] = []
        if fy != "ALL":
            where.append("financial_year = ?")
            params.append(fy)
        if annex != "ALL":
            where.append("source_annex = ?")
            params.append(annex)
        if search.strip():
            where.append("LOWER(bank_name_as_reported) LIKE ?")
            params.append(f"%{search.strip().lower()}%")

        bank_rows = con.execute(f"""
            SELECT source_annex, bank_name_as_reported, financial_year,
                   fraud_count, amount_involved_inr_crore, source_count, source_amount, answer_date
            FROM official.parliament_bankwise_reported_fraud
            WHERE {' AND '.join(where)}
            ORDER BY amount_involved_inr_crore DESC NULLS LAST
        """, params).fetchdf()

        bank_agg = con.execute(f"""
            SELECT source_annex, bank_name_as_reported,
                   SUM(fraud_count) AS total_cases,
                   ROUND(SUM(amount_involved_inr_crore), 2) AS total_amount_crore
            FROM official.parliament_bankwise_reported_fraud
            WHERE {' AND '.join(where)}
            GROUP BY source_annex, bank_name_as_reported
            ORDER BY total_amount_crore DESC NULLS LAST
            LIMIT 20
        """, params).fetchdf()

        op_trend = con.execute("""
            SELECT financial_year, operation, fraud_count, amount_involved_inr_crore, is_full_year
            FROM official.rbi_fraud_by_operation_2004_2025
            WHERE is_total_row = FALSE
            ORDER BY fy_start_year, operation
        """).fetchdf()

        op_summary = con.execute("""
            SELECT operation,
                   SUM(fraud_count) AS total_cases,
                   ROUND(SUM(amount_involved_inr_crore), 2) AS total_amount_crore
            FROM official.rbi_fraud_by_operation_2004_2025
            WHERE is_total_row = FALSE AND is_full_year = 1
            GROUP BY operation
            ORDER BY total_amount_crore DESC
        """).fetchdf()

        vintages = con.execute("""
            SELECT annual_report_vintage, financial_year, bank_group, fraud_count, amount_involved_inr_crore
            FROM official.rbi_fraud_by_bank_group_annual_reports
            WHERE is_total_row = FALSE
            ORDER BY annual_report_vintage, financial_year, amount_involved_inr_crore DESC NULLS LAST
        """).fetchdf()

        return {
            "data_type": "official_rbi_parliament",
            "note": (
                "Official RBI (>= INR 1 lakh) and Rajya Sabha Q18 (22 Jul 2025) figures. "
                "Amount involved is NOT actual net financial loss. Higher reported amounts do not imply weaker bank security."
            ),
            "bank_summary_top20": df_to_records(bank_agg),
            "bank_records": df_to_records(bank_rows.head(200)),
            "operation_summary": df_to_records(op_summary),
            "operation_trend": df_to_records(op_trend),
            "bank_group_vintages": df_to_records(vintages),
        }
    finally:
        con.close()


@app.get("/api/payments/digital")
def get_digital_payments(channel: str = Query("ALL")) -> dict[str, Any]:
    con = get_db()
    try:
        if channel == "ALL":
            monthly = con.execute("""
                SELECT month, financial_year, payment_system, volume_lakh, value_inr_crore, avg_txn_value_inr, is_aggregate_row
                FROM official.rbi_payment_system_monthly_latest
                ORDER BY month, payment_system
            """).fetchdf()
        else:
            monthly = con.execute("""
                SELECT month, financial_year, payment_system, volume_lakh, value_inr_crore, avg_txn_value_inr, is_aggregate_row
                FROM official.rbi_payment_system_monthly_latest
                WHERE payment_system = ?
                ORDER BY month
            """, [channel]).fetchdf()

        latest_mix = con.execute("""
            SELECT payment_system, volume_lakh, value_inr_crore, avg_txn_value_inr, month
            FROM official.rbi_payment_system_monthly_latest
            WHERE is_aggregate_row = FALSE
              AND month = (SELECT MAX(month) FROM official.rbi_payment_system_monthly_latest)
            ORDER BY value_inr_crore DESC
        """).fetchdf()

        annual = con.execute("""
            SELECT financial_year, payment_system, volume_lakh, value_inr_crore, avg_txn_value_inr
            FROM official.rbi_payment_system_annual
            WHERE payment_system IN ('UPI', 'NEFT', 'IMPS', 'RTGS', 'Credit Cards', 'Debit Cards')
            ORDER BY fy_start_year, payment_system
        """).fetchdf()

        cpfir = con.execute("""
            SELECT month, financial_year, fraud_volume_lakh, fraud_value_inr_crore,
                   one_in_x_payments_fraudulent, fraud_to_payment_value_bps
            FROM official.rbi_domestic_payment_fraud_monthly
            ORDER BY month
        """).fetchdf()

        # SEPARATE Synthetic UPI 2024 analytics
        syn_type = con.execute("""
            SELECT transaction_type, COUNT(*) AS txns, ROUND(SUM(amount_inr)/10000000.0, 2) AS value_crore,
                   ROUND(AVG(amount_inr), 2) AS avg_inr,
                   ROUND(AVG(CASE WHEN transaction_status='SUCCESS' THEN 1.0 ELSE 0.0 END)*100, 2) AS success_rate_pct,
                   SUM(fraud_flag) AS synthetic_frauds, ROUND(AVG(fraud_flag)*100, 4) AS synthetic_fraud_rate_pct
            FROM synthetic.upi_transactions_2024 GROUP BY transaction_type ORDER BY txns DESC
        """).fetchdf()

        syn_cat = con.execute("""
            SELECT merchant_category, COUNT(*) AS txns, ROUND(SUM(amount_inr)/10000000.0, 2) AS value_crore,
                   ROUND(AVG(amount_inr), 2) AS avg_inr, SUM(fraud_flag) AS synthetic_frauds
            FROM synthetic.upi_transactions_2024 GROUP BY merchant_category ORDER BY value_crore DESC
        """).fetchdf()

        syn_hour = con.execute("""
            SELECT hour_of_day, COUNT(*) AS txns, ROUND(AVG(amount_inr), 2) AS avg_inr,
                   SUM(fraud_flag) AS synthetic_frauds, ROUND(AVG(fraud_flag)*100, 4) AS synthetic_fraud_rate_pct
            FROM synthetic.upi_transactions_2024 GROUP BY hour_of_day ORDER BY hour_of_day
        """).fetchdf()

        syn_device = con.execute("""
            SELECT device_type, network_type, COUNT(*) AS txns,
                   ROUND(AVG(CASE WHEN transaction_status='SUCCESS' THEN 1.0 ELSE 0.0 END)*100, 2) AS success_rate_pct,
                   ROUND(AVG(fraud_flag)*100, 4) AS synthetic_fraud_rate_pct
            FROM synthetic.upi_transactions_2024 GROUP BY device_type, network_type ORDER BY txns DESC
        """).fetchdf()

        return {
            "official": {
                "data_type": "official_rbi",
                "monthly": df_to_records(monthly),
                "latest_channel_mix": df_to_records(latest_mix),
                "annual_core_channels": df_to_records(annual),
                "cpfir_domestic_fraud_monthly": df_to_records(cpfir),
            },
            "synthetic_upi_2024": {
                "data_type": "synthetic_kaggle_cc0",
                "disclaimer": "SYNTHETIC Kaggle CC0 UPI 2024 dataset (250,000 simulated transactions). Kept strictly separate from Official RBI totals.",
                "by_transaction_type": df_to_records(syn_type),
                "by_merchant_category": df_to_records(syn_cat),
                "by_hour": df_to_records(syn_hour),
                "by_device_network": df_to_records(syn_device),
            },
        }
    finally:
        con.close()


@app.get("/api/geospatial/states")
def get_geospatial_states(
    dataset: Literal["upi_transactions_2024", "indian_banking_transactions"] = "upi_transactions_2024",
) -> dict[str, Any]:
    con = get_db()
    try:
        if dataset == "upi_transactions_2024":
            states_df = con.execute("""
                SELECT sender_state AS state, COUNT(*) AS txn_count,
                       ROUND(SUM(amount_inr)/10000000.0, 2) AS total_value_crore,
                       ROUND(AVG(amount_inr), 2) AS avg_txn_value_inr,
                       SUM(fraud_flag) AS synthetic_fraud_count,
                       ROUND(AVG(fraud_flag)*100.0, 4) AS synthetic_fraud_rate_pct,
                       ROUND(AVG(CASE WHEN transaction_status='SUCCESS' THEN 1.0 ELSE 0.0 END)*100.0, 2) AS success_rate_pct
                FROM synthetic.upi_transactions_2024
                GROUP BY sender_state ORDER BY total_value_crore DESC
            """).fetchdf()
            mh_drill = con.execute("""
                SELECT merchant_category AS category, transaction_type, COUNT(*) AS txn_count,
                       ROUND(SUM(amount_inr)/10000000.0, 2) AS total_value_crore,
                       SUM(fraud_flag) AS synthetic_fraud_count,
                       ROUND(AVG(fraud_flag)*100.0, 4) AS synthetic_fraud_rate_pct
                FROM synthetic.upi_transactions_2024
                WHERE sender_state = 'Maharashtra'
                GROUP BY merchant_category, transaction_type ORDER BY total_value_crore DESC
            """).fetchdf()
        else:
            states_df = con.execute("""
                SELECT state, COUNT(*) AS txn_count, COUNT(DISTINCT customer_id) AS unique_customers,
                       ROUND(SUM(transaction_amount)/10000000.0, 2) AS total_value_crore,
                       ROUND(AVG(transaction_amount), 2) AS avg_txn_value_inr,
                       SUM(is_fraud) AS synthetic_fraud_count,
                       ROUND(AVG(is_fraud)*100.0, 4) AS synthetic_fraud_rate_pct,
                       ROUND(AVG(credit_score), 1) AS avg_credit_score
                FROM synthetic.indian_banking_transactions
                GROUP BY state ORDER BY total_value_crore DESC
            """).fetchdf()
            mh_drill = con.execute("""
                SELECT channel, transaction_type, COUNT(*) AS txn_count,
                       ROUND(SUM(transaction_amount)/10000000.0, 2) AS total_value_crore,
                       SUM(is_fraud) AS synthetic_fraud_count,
                       ROUND(AVG(is_fraud)*100.0, 4) AS synthetic_fraud_rate_pct
                FROM synthetic.indian_banking_transactions
                WHERE state = 'Maharashtra'
                GROUP BY channel, transaction_type ORDER BY total_value_crore DESC
            """).fetchdf()

        return {
            "dataset": dataset,
            "data_type": "synthetic_kaggle_cc0",
            "disclaimer": "SYNTHETIC TRANSACTION ANALYSIS — NOT an official Indian government or NCRB crime map. State-level only; no fabricated district/PIN observations.",
            "states": df_to_records(states_df),
            "maharashtra_drilldown": df_to_records(mh_drill),
        }
    finally:
        con.close()


@app.get("/api/credit-risk/npa")
def get_credit_risk_npa(bank_group: str = Query("Scheduled Commercial Banks")) -> dict[str, Any]:
    con = get_db()
    try:
        all_npa = con.execute("""
            SELECT * FROM official.rbi_npa_and_advances_by_bank_group
            ORDER BY bank_group, fy_start_year
        """).fetchdf()
        selected_npa = all_npa[all_npa["bank_group"] == bank_group]
        if len(selected_npa) == 0:
            selected_npa = all_npa[all_npa["bank_group"] == "Scheduled Commercial Banks"]

        movement = con.execute("""
            SELECT * FROM official.rbi_npa_movement_writeoffs_recovery
            WHERE section = 'Gross NPAs'
        """).fetchdf()

        return {
            "data_type": "official_rbi",
            "disclaimer": (
                "Official RBI portfolio-level NPA statistics (Table 50 & Table IV.9; FY 2024-25 provisional). "
                "Aggregate NPAs are NOT individual borrower default labels and must not be used for real lending decisions."
            ),
            "selected_bank_group": bank_group,
            "available_bank_groups": sorted(all_npa["bank_group"].unique().tolist()),
            "selected_trend": df_to_records(selected_npa),
            "all_groups_trend": df_to_records(all_npa),
            "fy2425_movement": df_to_records(movement),
        }
    finally:
        con.close()


@app.post("/api/credit-risk/expected-loss")
def simulate_expected_loss(req: ExpectedLossRequest) -> dict[str, Any]:
    pd_frac = req.pd_pct / 100.0
    lgd_frac = req.lgd_pct / 100.0
    base_el = pd_frac * lgd_frac * req.ead_inr_crore
    return {
        "is_hypothetical_simulation": True,
        "disclaimer": "Educational hypothetical Expected Loss (EL = PD x LGD x EAD) calculation from user-supplied assumptions. Not a credit rating or lending recommendation.",
        "inputs": req.model_dump(),
        "expected_loss_inr_crore": round(base_el, 4),
        "expected_loss_rate_pct": round(pd_frac * lgd_frac * 100.0, 4),
        "stress_scenarios": [
            {"scenario": "Baseline (User Inputs)", "pd_pct": req.pd_pct, "lgd_pct": req.lgd_pct, "el_inr_crore": round(base_el, 4)},
            {"scenario": "Mild Stress (+1.5x PD)", "pd_pct": round(min(req.pd_pct * 1.5, 100), 2), "lgd_pct": req.lgd_pct, "el_inr_crore": round(min(pd_frac * 1.5, 1.0) * lgd_frac * req.ead_inr_crore, 4)},
            {"scenario": "Severe Stress (+2.0x PD, +10pp LGD)", "pd_pct": round(min(req.pd_pct * 2.0, 100), 2), "lgd_pct": round(min(req.lgd_pct + 10, 100), 2), "el_inr_crore": round(min(pd_frac * 2.0, 1.0) * min(lgd_frac + 0.10, 1.0) * req.ead_inr_crore, 4)},
        ],
    }


@app.get("/api/ml/models")
def get_ml_models() -> dict[str, Any]:
    return load_json_report("ml_model_comparison.json")


@app.post("/api/ml/predict/banking")
def predict_banking_fraud(req: BankingFraudPredictRequest) -> dict[str, Any]:
    bundle = get_pipeline_bundle("indian_banking_transactions")
    pipe = bundle["pipeline"]
    row = pd.DataFrame([{
        "transaction_amount": req.transaction_amount,
        "log_amount": math.log1p(max(req.transaction_amount, 0.0)),
        "account_balance": req.account_balance,
        "amount_to_balance_ratio": min(req.transaction_amount / max(req.account_balance, 1.0), 100.0),
        "credit_score": req.credit_score,
        "has_loan": req.has_loan,
        "emi_amount": req.emi_amount,
        "transaction_hour": req.transaction_hour,
        "is_weekend": req.is_weekend,
        "is_night_hour": 1 if req.transaction_hour in (22, 23, 0, 1, 2, 3, 4, 5) else 0,
        "account_type": req.account_type,
        "transaction_type": req.transaction_type,
        "transaction_direction": req.transaction_direction,
        "merchant_category": req.merchant_category,
        "state": req.state,
        "channel": req.channel,
        "kyc_status": req.kyc_status,
    }])
    prob = float(pipe.predict_proba(row)[0, 1])
    return {
        "dataset": "indian_banking_transactions",
        "model_name": bundle["model_name"],
        "predicted_probability": round(prob, 5),
        "threshold_used": req.threshold,
        "flagged_simulated": bool(prob >= req.threshold),
        "risk_category": risk_category(prob),
        "is_synthetic_simulation": True,
        "disclaimer": "Educational prediction from model trained on synthetic Kaggle CC0 data. Not live Indian bank fraud detection.",
    }


@app.post("/api/ml/predict/upi")
def predict_upi_fraud(req: UpiFraudPredictRequest) -> dict[str, Any]:
    bundle = get_pipeline_bundle("upi_transactions_2024")
    pipe = bundle["pipeline"]
    row = pd.DataFrame([{
        "amount_inr": req.amount_inr,
        "log_amount": math.log1p(max(req.amount_inr, 0.0)),
        "hour_of_day": req.hour_of_day,
        "is_weekend": req.is_weekend,
        "is_night_hour": 1 if req.hour_of_day in (22, 23, 0, 1, 2, 3, 4, 5) else 0,
        "same_bank_transfer": 1 if req.sender_bank == req.receiver_bank else 0,
        "transaction_type": req.transaction_type,
        "merchant_category": req.merchant_category,
        "sender_age_group": req.sender_age_group,
        "receiver_age_group": req.receiver_age_group,
        "sender_state": req.sender_state,
        "sender_bank": req.sender_bank,
        "receiver_bank": req.receiver_bank,
        "device_type": req.device_type,
        "network_type": req.network_type,
    }])
    prob = float(pipe.predict_proba(row)[0, 1])
    return {
        "dataset": "upi_transactions_2024",
        "model_name": bundle["model_name"],
        "predicted_probability": round(prob, 5),
        "threshold_used": req.threshold,
        "flagged_simulated": bool(prob >= req.threshold),
        "risk_category": risk_category(prob),
        "is_synthetic_simulation": True,
        "disclaimer": "Educational prediction from model trained on synthetic Kaggle CC0 UPI 2024 data. Not live NPCI/bank monitoring.",
    }


@app.get("/api/fraud/investigation")
def get_fraud_investigation(
    dataset: Literal["indian_banking_transactions", "upi_transactions_2024"] = "indian_banking_transactions",
    threshold: float = Query(0.50, ge=0.01, le=0.99),
    risk: str = Query("ALL"),
    search: str = Query(""),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=5, le=100),
) -> dict[str, Any]:
    rows = load_json_report(f"fraud_investigation_{dataset}.json")
    filtered = []
    q = search.strip().lower()
    for r in rows:
        item = dict(r)
        item["alert_triggered_at_threshold"] = bool(item["predicted_probability"] >= threshold)
        if risk != "ALL" and item["risk_category"] != risk:
            continue
        if q and not any(q in str(item.get(k, "")).lower() for k in ("transaction_id", "customer_id", "state", "merchant_category", "channel")):
            continue
        filtered.append(item)
    total = len(filtered)
    start = (page - 1) * page_size
    return {
        "dataset": dataset,
        "is_synthetic_simulation": True,
        "disclaimer": "RESEARCH SIMULATION ONLY — Held-out synthetic transactions with SHAP explanations. Not live Indian banking surveillance.",
        "threshold": threshold,
        "total_records": total,
        "flagged_count": sum(1 for r in filtered if r["alert_triggered_at_threshold"]),
        "page": page,
        "page_size": page_size,
        "records": filtered[start : start + page_size],
    }


@app.get("/api/explainability/shap")
def get_shap_explainability(
    dataset: Literal["indian_banking_transactions", "upi_transactions_2024"] = "indian_banking_transactions",
) -> dict[str, Any]:
    ml = load_json_report("ml_model_comparison.json")
    ds = ml["datasets"][dataset]
    inv = load_json_report(f"fraud_investigation_{dataset}.json")
    return {
        "dataset": dataset,
        "data_type": "synthetic_kaggle_cc0",
        "shap_explainer_model": ds["shap_explainer_model"],
        "best_model": ds["best_model"],
        "global_shap_importance": ds["global_shap_importance"],
        "feature_psi_train_vs_test": ds["feature_psi_train_vs_test"],
        "shap_plot_url": f"/api/reports/{ds['shap_plot']}",
        "sample_local_explanations": inv[:15],
        "disclaimer": "SHAP values reflect model associations on synthetic data, not causal real-world banking mechanisms.",
    }


@app.get("/api/reports/{filename}")
def serve_report_asset(filename: str) -> FileResponse:
    safe_name = Path(filename).name
    path = REPORTS_DIR / safe_name
    if not path.exists():
        raise HTTPException(status_code=404, detail="Report asset not found.")
    return FileResponse(path)


@app.get("/api/segmentation")
def get_segmentation() -> dict[str, Any]:
    return load_json_report("customer_segmentation_results.json")


@app.get("/api/forecasting")
def get_forecasting(series: str | None = None) -> dict[str, Any]:
    fc = load_json_report("financial_forecasting_results.json")
    if series:
        if series not in fc["series"]:
            raise HTTPException(status_code=404, detail=f"Unknown series '{series}'")
        return {"disclaimer": fc["disclaimer"], "series": fc["series"][series]}
    return fc


@app.get("/api/sql/queries")
def get_sql_queries(category: str = Query("ALL"), search: str = Query("")) -> dict[str, Any]:
    sql_data = load_json_report("sql_analytics_results.json")
    queries = sql_data["queries"]
    if category != "ALL":
        queries = [q for q in queries if q["category"] == category]
    if search.strip():
        s = search.strip().lower()
        queries = [q for q in queries if s in q["title"].lower() or s in q["sql"].lower() or s in q["technique"].lower()]
    categories = sorted(list({q["category"] for q in sql_data["queries"]}))
    return {
        "total_queries": sql_data["total_queries"],
        "queries_passed": sql_data["queries_passed"],
        "filtered_count": len(queries),
        "categories": categories,
        "queries": queries,
    }


@app.get("/api/statistics")
def get_statistics() -> dict[str, Any]:
    return load_json_report("statistical_research_results.json")


@app.get("/api/exports/{export_name}")
def download_csv_export(export_name: str) -> StreamingResponse:
    mapping = {
        "data_quality": REPORTS_DIR / "data_quality_report.csv",
        "bank_fraud": ROOT / "powerbi" / "exports" / "official_parliament_bankwise_reported_fraud.csv",
        "npa_trends": ROOT / "powerbi" / "exports" / "official_rbi_npa_and_advances_by_bank_group.csv",
        "digital_payments": ROOT / "powerbi" / "exports" / "official_rbi_payment_system_monthly_latest.csv",
        "customer_segments": ROOT / "data" / "exports" / "customer_segments_summary.csv",
        "financial_forecasts": ROOT / "data" / "exports" / "financial_forecasts.csv",
        "model_evaluations": ROOT / "powerbi" / "exports" / "synthetic_model_evaluations.csv",
    }
    if export_name not in mapping or not mapping[export_name].exists():
        raise HTTPException(status_code=404, detail=f"Export '{export_name}' not available.")
    content = mapping[export_name].read_bytes()
    return StreamingResponse(
        io.BytesIO(content),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=finguard_india_360_{export_name}.csv"},
    )


# Serve built React SPA if present
if FRONTEND_DIST.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIST), html=True), name="frontend")
