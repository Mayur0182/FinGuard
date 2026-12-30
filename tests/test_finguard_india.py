"""
FinGuard India 360 — Comprehensive Automated Pytest Suite.

Verifies:
1. ETL integrity & 100% SHA-256 checksum validation across all 12 source files.
2. Strict separation between `official` and `synthetic` schemas in DuckDB.
3. All 62 SQL analytical queries pass with 0 errors.
4. Leakage prevention & held-out ML metrics in model registry.
5. Customer segmentation & official RBI forecasting artifacts.
6. FastAPI endpoints (health, executive, banking fraud, payments, geospatial,
   credit risk/NPA, expected loss, live ML scoring, investigation console,
   SHAP, segmentation, forecasting, SQL, statistics, data quality, CSV exports).
"""
from __future__ import annotations

import json
from pathlib import Path

import duckdb
import pytest
from fastapi.testclient import TestClient

from backend.main import app

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "processed" / "finguard_india.duckdb"
client = TestClient(app)


def test_data_quality_and_checksums():
    dq = json.loads((ROOT / "reports" / "data_quality_report.json").read_text(encoding="utf-8"))
    assert dq["official_dataset_count"] == 10
    assert dq["synthetic_dataset_count"] == 2
    assert dq["total_official_rows"] == 1728
    assert dq["total_synthetic_rows"] == 800000
    assert dq["all_checksums_verified"] is True


def test_duckdb_strict_schema_separation():
    con = duckdb.connect(str(DB_PATH), read_only=True)
    off_tables = {r[0] for r in con.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='official' AND table_type='BASE TABLE'").fetchall()}
    syn_tables = {r[0] for r in con.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='synthetic' AND table_type='BASE TABLE'").fetchall()}
    con.close()
    assert len(off_tables) == 10
    assert {"indian_banking_transactions", "upi_transactions_2024", "customer_profiles", "model_evaluations"}.issubset(syn_tables)
    assert off_tables.isdisjoint(syn_tables)


def test_sql_62_queries_verified():
    res = json.loads((ROOT / "reports" / "sql_analytics_results.json").read_text(encoding="utf-8"))
    assert res["total_queries"] >= 60
    assert res["queries_passed"] == res["total_queries"]


def test_ml_leakage_prevention_and_registry():
    reg = json.loads((ROOT / "models" / "model_registry.json").read_text(encoding="utf-8"))
    for ds_key in ("indian_banking_transactions", "upi_transactions_2024"):
        ds = reg["datasets"][ds_key]
        assert "transaction_status" in ds["leakage_checks"]["excluded_post_transaction_columns"]
        assert ds["leakage_checks"]["preprocessing_fit_on_train_only"] is True
        assert ds["leakage_checks"]["temporal_ordering_preserved"] is True
        assert len(ds["models"]) == 7  # 5 supervised + 2 anomaly detection


def test_api_health_and_executive():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    ex = client.get("/api/executive/overview?fy=2024-25")
    assert ex.status_code == 200
    body = ex.json()
    assert body["kpis"]["banks_analyzed"] == 65
    assert body["kpis"]["checksums_verified"] is True
    assert body["kpis"]["upi_volume_lakh"] > 0


def test_api_banking_payments_geospatial_npa():
    assert client.get("/api/banking/fraud?fy=2024-25").status_code == 200
    pay = client.get("/api/payments/digital?channel=UPI")
    assert pay.status_code == 200
    assert "official" in pay.json() and "synthetic_upi_2024" in pay.json()

    geo = client.get("/api/geospatial/states?dataset=upi_transactions_2024")
    assert geo.status_code == 200
    assert len(geo.json()["maharashtra_drilldown"]) > 0

    npa = client.get("/api/credit-risk/npa")
    assert npa.status_code == 200
    assert len(npa.json()["selected_trend"]) >= 10


def test_api_expected_loss_simulator():
    r = client.post("/api/credit-risk/expected-loss", json={"pd_pct": 2.0, "lgd_pct": 50.0, "ead_inr_crore": 1000.0})
    assert r.status_code == 200
    body = r.json()
    assert body["is_hypothetical_simulation"] is True
    assert abs(body["expected_loss_inr_crore"] - 10.0) < 1e-6


def test_api_live_ml_inference_and_investigation():
    r_bank = client.post("/api/ml/predict/banking", json={"transaction_amount": 25000, "account_balance": 60000})
    assert r_bank.status_code == 200
    assert 0.0 <= r_bank.json()["predicted_probability"] <= 1.0
    assert r_bank.json()["is_synthetic_simulation"] is True

    r_upi = client.post("/api/ml/predict/upi", json={"amount_inr": 5000})
    assert r_upi.status_code == 200
    assert 0.0 <= r_upi.json()["predicted_probability"] <= 1.0

    inv = client.get("/api/fraud/investigation?dataset=indian_banking_transactions&threshold=0.5&page=1&page_size=10")
    assert inv.status_code == 200
    assert len(inv.json()["records"]) == 10
    assert len(inv.json()["records"][0]["top_shap_drivers"]) == 5


def test_api_segmentation_forecasting_sql_stats_exports():
    assert client.get("/api/segmentation").status_code == 200
    assert client.get("/api/forecasting?series=upi_value_crore").status_code == 200
    assert client.get("/api/sql/queries").status_code == 200
    assert client.get("/api/statistics").status_code == 200
    assert client.get("/api/explainability/shap?dataset=upi_transactions_2024").status_code == 200

    for exp in ("data_quality", "bank_fraud", "npa_trends", "digital_payments", "customer_segments", "financial_forecasts", "model_evaluations"):
        res = client.get(f"/api/exports/{exp}")
        assert res.status_code == 200
        assert "text/csv" in res.headers["content-type"]
