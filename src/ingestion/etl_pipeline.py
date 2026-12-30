"""
FinGuard India 360 — Automated ETL, Validation, Parquet & DuckDB Pipeline.

Preserves original source snapshots untouched, verifies SHA-256 checksums,
separates official RBI/Parliament data from synthetic Indian transaction datasets,
validates schemas/missingness/duplicates/ranges, writes Parquet & processed CSVs,
loads a dual-schema DuckDB analytical database (`official` and `synthetic`),
and emits a comprehensive Data Quality Report + Data Dictionary.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OFFICIAL_RAW_DIR = ROOT / "data" / "official" / "data"
SYNTHETIC_RAW_DIR = ROOT / "data" / "synthetic" / "data"
PROCESSED_OFFICIAL_DIR = ROOT / "data" / "processed" / "official"
PROCESSED_SYNTHETIC_DIR = ROOT / "data" / "processed" / "synthetic"
PARQUET_OFFICIAL_DIR = ROOT / "data" / "parquet" / "official"
PARQUET_SYNTHETIC_DIR = ROOT / "data" / "parquet" / "synthetic"
EXPORTS_DIR = ROOT / "data" / "exports"
REPORTS_DIR = ROOT / "reports"
DOCS_DIR = ROOT / "docs"
DB_PATH = ROOT / "data" / "processed" / "finguard_india.duckdb"


OFFICIAL_DATASETS: dict[str, dict[str, Any]] = {
    "parliament_bankwise_reported_fraud": {
        "file": "parliament_bankwise_reported_fraud.csv",
        "domain": "official_banking_fraud",
        "units": {"fraud_count": "count", "amount_involved_inr_crore": "INR crore"},
        "notes": "Rajya Sabha Q18 (22 Jul 2025). Frauds >= INR 1 lakh. Blank values reflect source dashes; not coerced to 0.",
    },
    "rbi_domestic_payment_fraud_monthly": {
        "file": "rbi_domestic_payment_fraud_monthly.csv",
        "domain": "official_payment_fraud",
        "units": {
            "fraud_volume_lakh": "lakh",
            "fraud_value_inr_crore": "INR crore",
            "one_in_x_payments_fraudulent": "ratio",
            "fraud_to_payment_value_bps": "basis points",
        },
        "notes": "RBI CPFIR monthly domestic payment fraud; system-wide, provisional, excludes attempts.",
    },
    "rbi_fraud_by_bank_group_annual_reports": {
        "file": "rbi_fraud_by_bank_group_annual_reports.csv",
        "domain": "official_banking_fraud",
        "units": {"fraud_count": "count", "amount_involved_inr_crore": "INR crore"},
        "notes": "RBI Annual Reports 2023-24 & 2025-26 vintages. Do not sum vintages or Total with subgroups.",
    },
    "rbi_fraud_by_operation_2004_2025": {
        "file": "rbi_fraud_by_operation_2004_2025.csv",
        "domain": "official_banking_fraud",
        "units": {"fraud_count": "count", "amount_involved_inr_crore": "INR crore"},
        "notes": "FY 2004-05 to FY 2024-25 full years + partial FY 2025-26 (through Sep 2025). Do not sum Total with operations.",
    },
    "rbi_fraud_by_operation_annual_reports": {
        "file": "rbi_fraud_by_operation_annual_reports.csv",
        "domain": "official_banking_fraud",
        "units": {"fraud_count": "count", "amount_involved_inr_crore": "INR crore"},
        "notes": "Separate reporting vintages (2023-24 vs 2025-26). Do not sum vintages or Total with operations.",
    },
    "rbi_npa_and_advances_by_bank_group": {
        "file": "rbi_npa_and_advances_by_bank_group.csv",
        "domain": "official_npa_credit",
        "units": {
            "gross_advances_inr_crore": "INR crore",
            "net_advances_inr_crore": "INR crore",
            "gross_npa_inr_crore": "INR crore",
            "net_npa_inr_crore": "INR crore",
            "gross_npa_pct_gross_advances": "percent",
            "net_npa_pct_net_advances": "percent",
        },
        "notes": "RBI Handbook Table 50 (FY 2013-14 to FY 2024-25 provisional). Portfolio-level metrics only.",
    },
    "rbi_npa_movement_writeoffs_recovery": {
        "file": "rbi_npa_movement_writeoffs_recovery.csv",
        "domain": "official_npa_credit",
        "units": {"value": "INR crore or percent (see unit column)"},
        "notes": "RBI Table IV.9 NPA movement (Opening, Additions, Reductions: Recovered/Upgradations/Written-off, Closing).",
    },
    "rbi_payment_system_annual": {
        "file": "rbi_payment_system_annual.csv",
        "domain": "official_payments",
        "units": {"volume_lakh": "lakh", "value_inr_crore": "INR crore"},
        "notes": "RBI Handbook Table 58 (FY 2021-22 to FY 2025-26). Hierarchical categories overlap; do not double count.",
    },
    "rbi_payment_system_monthly_latest": {
        "file": "rbi_payment_system_monthly_latest.csv",
        "domain": "official_payments",
        "units": {"volume_lakh": "lakh", "value_inr_crore": "INR crore"},
        "notes": "Latest observed RBI PSI vintage per (month, payment_system). Total Digital Payments overlaps components.",
    },
    "rbi_payment_system_monthly_vintages": {
        "file": "rbi_payment_system_monthly_vintages.csv",
        "domain": "official_payments",
        "units": {"volume_lakh": "lakh", "value_inr_crore": "INR crore"},
        "notes": "24 monthly publication snapshots preserving revisions. Intentionally repeats months across vintages.",
    },
}

SYNTHETIC_DATASETS: dict[str, dict[str, Any]] = {
    "indian_banking_transactions": {
        "file": "indian_banking_transactions.csv",
        "domain": "synthetic_banking",
        "target": "is_fraud",
        "notes": "SYNTHETIC Kaggle CC0 dataset (2019-2024, 550,000 rows). Not real Indian bank transactions.",
    },
    "upi_transactions_2024": {
        "file": "upi_transactions_2024.csv",
        "domain": "synthetic_upi",
        "target": "fraud_flag",
        "notes": "SYNTHETIC Kaggle CC0 dataset (2024, 250,000 rows). Not real NPCI/bank UPI transactions.",
    },
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_expected_hashes() -> dict[str, str]:
    expected: dict[str, str] = {}
    off_inv = ROOT / "data" / "official" / "docs" / "source_inventory.csv"
    if off_inv.exists():
        inv_df = pd.read_csv(off_inv)
        for _, row in inv_df.iterrows():
            expected[str(row["file"]).strip()] = str(row["sha256"]).strip()
    syn_inv = ROOT / "data" / "synthetic" / "docs" / "measured_inventory.json"
    if syn_inv.exists():
        for item in json.loads(syn_inv.read_text(encoding="utf-8")):
            expected[str(item["file"]).strip()] = str(item["sha256"]).strip()
    return expected


def normalize_fy_start_year(fy: Any) -> int | None:
    if pd.isna(fy):
        return None
    s = str(fy).strip().replace("FY", "").strip()
    if "-" in s:
        try:
            return int(s.split("-")[0])
        except ValueError:
            return None
    return None


def month_to_indian_fy(month_str: Any) -> str | None:
    if pd.isna(month_str):
        return None
    s = str(month_str).strip()
    try:
        year = int(s[:4])
        month = int(s[5:7])
        if month >= 4:
            return f"{year}-{str(year + 1)[-2:]}"
        return f"{year - 1}-{str(year)[-2:]}"
    except Exception:
        return None


def profile_dataframe(
    name: str,
    df_raw: pd.DataFrame,
    df_clean: pd.DataFrame,
    source_path: Path,
    source_type: str,
    expected_hash: str | None,
    notes: str,
    numeric_nonneg_cols: list[str] | None = None,
) -> dict[str, Any]:
    actual_hash = sha256_file(source_path)
    checksum_ok = (expected_hash == actual_hash) if expected_hash else None
    missing_pct = {
        col: round(float(df_clean[col].isna().mean() * 100), 4)
        for col in df_clean.columns
    }
    total_cells = int(df_clean.shape[0] * df_clean.shape[1])
    total_missing = int(df_clean.isna().sum().sum())
    completeness_pct = round(100.0 * (1.0 - total_missing / max(total_cells, 1)), 4)
    dup_count = int(df_clean.duplicated().sum())

    range_violations: dict[str, int] = {}
    for col in numeric_nonneg_cols or []:
        if col in df_clean.columns:
            neg = int((pd.to_numeric(df_clean[col], errors="coerce") < 0).sum())
            if neg > 0:
                range_violations[col] = neg

    return {
        "dataset": name,
        "file": source_path.name,
        "source_type": source_type,
        "raw_rows": int(len(df_raw)),
        "processed_rows": int(len(df_clean)),
        "columns": int(df_clean.shape[1]),
        "column_names": list(df_clean.columns),
        "dtypes": {c: str(t) for c, t in df_clean.dtypes.items()},
        "missing_cells": total_missing,
        "completeness_pct": completeness_pct,
        "missing_pct_by_column": missing_pct,
        "duplicate_rows": dup_count,
        "numeric_range_violations": range_violations,
        "sha256": actual_hash,
        "checksum_verified": checksum_ok,
        "notes": notes,
        "processed_at_utc": datetime.now(timezone.utc).isoformat(),
    }


def clean_official_table(name: str, df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out.columns = [c.strip().lower().replace(" ", "_") for c in out.columns]
    for col in out.select_dtypes(include=["object"]).columns:
        out[col] = out[col].astype("string").str.strip()

    if "financial_year" in out.columns:
        out["fy_start_year"] = out["financial_year"].apply(normalize_fy_start_year).astype("Int64")

    if "month" in out.columns:
        out["financial_year"] = out["month"].apply(month_to_indian_fy)
        out["fy_start_year"] = out["financial_year"].apply(normalize_fy_start_year).astype("Int64")

    if name in ("rbi_payment_system_annual", "rbi_payment_system_monthly_latest", "rbi_payment_system_monthly_vintages"):
        # ATV (INR) = (value_inr_crore / volume_lakh) * 100 when volume_lakh > 0
        vol = pd.to_numeric(out["volume_lakh"], errors="coerce")
        val = pd.to_numeric(out["value_inr_crore"], errors="coerce")
        out["avg_txn_value_inr"] = np.where(vol > 0, (val / vol) * 100.0, np.nan).round(2)

    if name == "rbi_fraud_by_operation_2004_2025":
        out["is_total_row"] = out["operation"].str.lower().eq("total")
    elif name == "rbi_fraud_by_operation_annual_reports":
        out["is_total_row"] = out["operation"].str.lower().eq("total")
    elif name == "rbi_fraud_by_bank_group_annual_reports":
        out["is_total_row"] = out["bank_group"].str.lower().eq("total")
    elif name == "rbi_payment_system_monthly_latest":
        out["is_aggregate_row"] = out["payment_system"].str.lower().eq("total digital payments")
    elif name == "rbi_payment_system_monthly_vintages":
        out["is_aggregate_row"] = out["payment_system"].str.lower().eq("total digital payments")
    elif name == "rbi_npa_and_advances_by_bank_group":
        out["is_aggregate_group"] = out["bank_group"].str.lower().eq("scheduled commercial banks")
        # Provision Coverage proxy: (Gross NPA - Net NPA) / Gross NPA * 100
        gnpa = pd.to_numeric(out["gross_npa_inr_crore"], errors="coerce")
        nnpa = pd.to_numeric(out["net_npa_inr_crore"], errors="coerce")
        out["provision_coverage_proxy_pct"] = np.where(gnpa > 0, ((gnpa - nnpa) / gnpa) * 100.0, np.nan).round(2)

    return out


def clean_synthetic_banking(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out.columns = [c.strip().lower().replace(" ", "_") for c in out.columns]
    for col in out.select_dtypes(include=["object"]).columns:
        out[col] = out[col].astype("string").str.strip()

    dt = pd.to_datetime(out["transaction_date"] + " " + out["transaction_time"], errors="coerce")
    out["timestamp"] = dt
    out["year"] = dt.dt.year.astype("Int32")
    out["month"] = dt.dt.strftime("%Y-%m")
    out["financial_year"] = out["month"].apply(month_to_indian_fy)
    out["day_of_week"] = dt.dt.day_name()
    out["is_weekend"] = (dt.dt.dayofweek >= 5).astype("int8")
    out["loan_type"] = out["loan_type"].fillna("None")
    # Amount bands in INR
    bins = [-0.01, 500, 2000, 10000, 50000, 200000, float("inf")]
    labels = ["<=500", "501-2K", "2K-10K", "10K-50K", "50K-2L", ">2L"]
    out["amount_band"] = pd.cut(out["transaction_amount"], bins=bins, labels=labels).astype(str)
    out["is_synthetic"] = True
    return out


def clean_synthetic_upi(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    rename_map = {
        "transaction id": "transaction_id",
        "transaction type": "transaction_type",
        "amount (INR)": "amount_inr",
    }
    out = out.rename(columns=rename_map)
    out.columns = [c.strip().lower().replace(" ", "_") for c in out.columns]
    for col in out.select_dtypes(include=["object"]).columns:
        out[col] = out[col].astype("string").str.strip()

    dt = pd.to_datetime(out["timestamp"], errors="coerce")
    out["timestamp"] = dt
    out["month"] = dt.dt.strftime("%Y-%m")
    out["financial_year"] = out["month"].apply(month_to_indian_fy)
    bins = [-0.01, 200, 1000, 5000, 20000, 100000, float("inf")]
    labels = ["<=200", "201-1K", "1K-5K", "5K-20K", "20K-1L", ">1L"]
    out["amount_band"] = pd.cut(out["amount_inr"], bins=bins, labels=labels).astype(str)
    out["is_synthetic"] = True
    return out


def build_data_dictionary_markdown(quality_records: list[dict[str, Any]]) -> str:
    lines = [
        "# FinGuard India 360 — Data Dictionary",
        "",
        "Generated automatically by `src/ingestion/etl_pipeline.py` from verified source schemas.",
        "Official RBI/Parliament tables (`official` schema) and Synthetic Kaggle CC0 tables (`synthetic` schema) are strictly separated.",
        "",
    ]
    for rec in quality_records:
        lines.append(f"## `{rec['dataset']}` ({rec['source_type']})")
        lines.append(f"- **Source File**: `{rec['file']}`")
        lines.append(f"- **Rows**: {rec['processed_rows']:,} (Raw: {rec['raw_rows']:,}) | **Columns**: {rec['columns']}")
        lines.append(f"- **Completeness**: {rec['completeness_pct']}% | **Duplicate Rows**: {rec['duplicate_rows']:,}")
        lines.append(f"- **SHA-256 Verified**: `{rec['checksum_verified']}` (`{rec['sha256'][:16]}...`)")
        lines.append(f"- **Notes**: {rec['notes']}")
        lines.append("")
        lines.append("| Column | Data Type | Missing % |")
        lines.append("|---|---|---:|")
        for col in rec["column_names"]:
            lines.append(f"| `{col}` | `{rec['dtypes'][col]}` | {rec['missing_pct_by_column'][col]:.4f}% |")
        lines.append("")
    return "\n".join(lines)


def run_etl() -> dict[str, Any]:
    for d in (
        PROCESSED_OFFICIAL_DIR,
        PROCESSED_SYNTHETIC_DIR,
        PARQUET_OFFICIAL_DIR,
        PARQUET_SYNTHETIC_DIR,
        EXPORTS_DIR,
        REPORTS_DIR,
        DOCS_DIR,
    ):
        d.mkdir(parents=True, exist_ok=True)

    expected_hashes = load_expected_hashes()
    quality_records: list[dict[str, Any]] = []

    if DB_PATH.exists():
        DB_PATH.unlink()
    con = duckdb.connect(str(DB_PATH))
    con.execute("CREATE SCHEMA IF NOT EXISTS official;")
    con.execute("CREATE SCHEMA IF NOT EXISTS synthetic;")

    print("=== Processing Official Indian Banking Datasets ===")
    for name, meta in OFFICIAL_DATASETS.items():
        raw_path = OFFICIAL_RAW_DIR / meta["file"]
        df_raw = pd.read_csv(raw_path)
        df_clean = clean_official_table(name, df_raw)

        # Save Parquet & processed CSV
        pq_path = PARQUET_OFFICIAL_DIR / f"{name}.parquet"
        csv_path = PROCESSED_OFFICIAL_DIR / f"{name}.csv"
        df_clean.to_parquet(pq_path, index=False)
        df_clean.to_csv(csv_path, index=False)

        # Load into DuckDB official schema
        con.execute(f"CREATE OR REPLACE TABLE official.{name} AS SELECT * FROM read_parquet('{pq_path.as_posix()}');")

        nonneg = [
            c for c in df_clean.columns
            if any(k in c for k in ("count", "amount", "volume", "value", "advances", "npa", "bps"))
            and df_clean[c].dtype != "string" and df_clean[c].dtype != "object"
        ]
        rec = profile_dataframe(
            name=name,
            df_raw=df_raw,
            df_clean=df_clean,
            source_path=raw_path,
            source_type="official_rbi_parliament",
            expected_hash=expected_hashes.get(meta["file"]),
            notes=meta["notes"],
            numeric_nonneg_cols=nonneg,
        )
        quality_records.append(rec)
        print(f"  [OFFICIAL] {name}: {len(df_clean):,} rows, {df_clean.shape[1]} cols, checksum={rec['checksum_verified']}")

    print("\n=== Processing Synthetic Indian Transaction Datasets ===")
    # 1. Indian Banking Transactions (550K)
    bank_path = SYNTHETIC_RAW_DIR / "indian_banking_transactions.csv"
    df_bank_raw = pd.read_csv(bank_path)
    df_bank_clean = clean_synthetic_banking(df_bank_raw)
    pq_bank = PARQUET_SYNTHETIC_DIR / "indian_banking_transactions.parquet"
    df_bank_clean.to_parquet(pq_bank, index=False)
    con.execute(f"CREATE OR REPLACE TABLE synthetic.indian_banking_transactions AS SELECT * FROM read_parquet('{pq_bank.as_posix()}');")
    rec_bank = profile_dataframe(
        name="indian_banking_transactions",
        df_raw=df_bank_raw,
        df_clean=df_bank_clean,
        source_path=bank_path,
        source_type="synthetic_kaggle_cc0",
        expected_hash=expected_hashes.get("indian_banking_transactions.csv"),
        notes=SYNTHETIC_DATASETS["indian_banking_transactions"]["notes"],
        numeric_nonneg_cols=["transaction_amount", "emi_amount", "credit_score"],
    )
    quality_records.append(rec_bank)
    print(f"  [SYNTHETIC] indian_banking_transactions: {len(df_bank_clean):,} rows, fraud={int(df_bank_clean['is_fraud'].sum()):,}, checksum={rec_bank['checksum_verified']}")

    # Derived customer profiles (from genuine simulation customer_id in indian_banking_transactions)
    con.execute("""
        CREATE OR REPLACE TABLE synthetic.customer_profiles AS
        SELECT
            customer_id,
            COUNT(*) AS txn_count,
            ROUND(SUM(transaction_amount), 2) AS total_spend_inr,
            ROUND(AVG(transaction_amount), 2) AS avg_spend_inr,
            ROUND(MAX(transaction_amount), 2) AS max_spend_inr,
            ROUND(STDDEV_POP(transaction_amount), 2) AS std_spend_inr,
            ROUND(AVG(account_balance), 2) AS avg_account_balance_inr,
            ROUND(AVG(credit_score), 1) AS avg_credit_score,
            MAX(has_loan) AS has_loan,
            ROUND(AVG(emi_amount), 2) AS avg_emi_inr,
            MODE(account_type) AS primary_account_type,
            MODE(transaction_type) AS preferred_payment_method,
            MODE(merchant_category) AS preferred_merchant_category,
            MODE(state) AS primary_state,
            MODE(channel) AS preferred_channel,
            ROUND(AVG(is_weekend) * 100.0, 2) AS weekend_txn_pct,
            SUM(is_fraud) AS synthetic_fraud_txn_count,
            ROUND(AVG(is_fraud) * 100.0, 4) AS synthetic_fraud_rate_pct,
            MIN(timestamp) AS first_txn_ts,
            MAX(timestamp) AS last_txn_ts
        FROM synthetic.indian_banking_transactions
        GROUP BY customer_id;
    """)
    cust_cnt = con.execute("SELECT COUNT(*) FROM synthetic.customer_profiles").fetchone()[0]
    con.execute(f"COPY synthetic.customer_profiles TO '{(PARQUET_SYNTHETIC_DIR / 'customer_profiles.parquet').as_posix()}' (FORMAT PARQUET);")
    print(f"  [SYNTHETIC DERIVED] customer_profiles: {cust_cnt:,} unique simulated customers")

    # 2. UPI Transactions 2024 (250K)
    upi_path = SYNTHETIC_RAW_DIR / "upi_transactions_2024.csv"
    df_upi_raw = pd.read_csv(upi_path)
    df_upi_clean = clean_synthetic_upi(df_upi_raw)
    pq_upi = PARQUET_SYNTHETIC_DIR / "upi_transactions_2024.parquet"
    df_upi_clean.to_parquet(pq_upi, index=False)
    con.execute(f"CREATE OR REPLACE TABLE synthetic.upi_transactions_2024 AS SELECT * FROM read_parquet('{pq_upi.as_posix()}');")
    rec_upi = profile_dataframe(
        name="upi_transactions_2024",
        df_raw=df_upi_raw,
        df_clean=df_upi_clean,
        source_path=upi_path,
        source_type="synthetic_kaggle_cc0",
        expected_hash=expected_hashes.get("upi_transactions_2024.csv"),
        notes=SYNTHETIC_DATASETS["upi_transactions_2024"]["notes"],
        numeric_nonneg_cols=["amount_inr", "hour_of_day"],
    )
    quality_records.append(rec_upi)
    print(f"  [SYNTHETIC] upi_transactions_2024: {len(df_upi_clean):,} rows, fraud={int(df_upi_clean['fraud_flag'].sum()):,}, checksum={rec_upi['checksum_verified']}")

    # Create analytical views in DuckDB
    con.execute("""
        CREATE OR REPLACE VIEW official.v_bank_fraud_summary AS
        SELECT
            source_annex,
            bank_name_as_reported,
            COUNT(DISTINCT financial_year) AS years_reported,
            SUM(fraud_count) AS total_fraud_count,
            ROUND(SUM(amount_involved_inr_crore), 2) AS total_amount_inr_crore,
            ROUND(SUM(amount_involved_inr_crore) / NULLIF(SUM(fraud_count), 0), 4) AS avg_amount_per_case_crore
        FROM official.parliament_bankwise_reported_fraud
        GROUP BY source_annex, bank_name_as_reported;
    """)
    con.execute("""
        CREATE OR REPLACE VIEW official.v_payment_monthly_growth AS
        SELECT
            month,
            financial_year,
            payment_system,
            volume_lakh,
            value_inr_crore,
            avg_txn_value_inr,
            ROUND((volume_lakh - LAG(volume_lakh) OVER (PARTITION BY payment_system ORDER BY month))
                  / NULLIF(LAG(volume_lakh) OVER (PARTITION BY payment_system ORDER BY month), 0) * 100, 2) AS mom_volume_growth_pct,
            ROUND((value_inr_crore - LAG(value_inr_crore) OVER (PARTITION BY payment_system ORDER BY month))
                  / NULLIF(LAG(value_inr_crore) OVER (PARTITION BY payment_system ORDER BY month), 0) * 100, 2) AS mom_value_growth_pct,
            is_aggregate_row
        FROM official.rbi_payment_system_monthly_latest;
    """)
    con.execute("""
        CREATE OR REPLACE VIEW synthetic.v_state_upi_summary AS
        SELECT
            sender_state AS state,
            COUNT(*) AS txn_count,
            SUM(amount_inr) AS total_value_inr,
            ROUND(AVG(amount_inr), 2) AS avg_txn_value_inr,
            SUM(fraud_flag) AS synthetic_fraud_count,
            ROUND(AVG(fraud_flag) * 100.0, 4) AS synthetic_fraud_rate_pct,
            ROUND(AVG(CASE WHEN transaction_status = 'SUCCESS' THEN 1.0 ELSE 0.0 END) * 100.0, 2) AS success_rate_pct
        FROM synthetic.upi_transactions_2024
        GROUP BY sender_state;
    """)
    con.execute("""
        CREATE OR REPLACE VIEW synthetic.v_state_banking_summary AS
        SELECT
            state,
            COUNT(*) AS txn_count,
            COUNT(DISTINCT customer_id) AS unique_customers,
            ROUND(SUM(transaction_amount), 2) AS total_value_inr,
            ROUND(AVG(transaction_amount), 2) AS avg_txn_value_inr,
            SUM(is_fraud) AS synthetic_fraud_count,
            ROUND(AVG(is_fraud) * 100.0, 4) AS synthetic_fraud_rate_pct,
            ROUND(AVG(credit_score), 1) AS avg_credit_score
        FROM synthetic.indian_banking_transactions
        GROUP BY state;
    """)

    con.close()

    # Save quality report JSON & CSV
    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "official_dataset_count": len(OFFICIAL_DATASETS),
        "synthetic_dataset_count": len(SYNTHETIC_DATASETS),
        "total_official_rows": sum(r["processed_rows"] for r in quality_records if r["source_type"] == "official_rbi_parliament"),
        "total_synthetic_rows": sum(r["processed_rows"] for r in quality_records if r["source_type"] == "synthetic_kaggle_cc0"),
        "all_checksums_verified": all(r["checksum_verified"] is True for r in quality_records),
        "datasets": quality_records,
    }
    (REPORTS_DIR / "data_quality_report.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    flat_rows = [
        {
            "dataset": r["dataset"],
            "file": r["file"],
            "source_type": r["source_type"],
            "raw_rows": r["raw_rows"],
            "processed_rows": r["processed_rows"],
            "columns": r["columns"],
            "missing_cells": r["missing_cells"],
            "completeness_pct": r["completeness_pct"],
            "duplicate_rows": r["duplicate_rows"],
            "checksum_verified": r["checksum_verified"],
            "sha256": r["sha256"],
        }
        for r in quality_records
    ]
    pd.DataFrame(flat_rows).to_csv(REPORTS_DIR / "data_quality_report.csv", index=False)

    # Save Data Dictionary
    (DOCS_DIR / "DATA_DICTIONARY.md").write_text(build_data_dictionary_markdown(quality_records), encoding="utf-8")
    print(f"\nETL complete! Official rows={summary['total_official_rows']:,}, Synthetic rows={summary['total_synthetic_rows']:,}, All checksums verified={summary['all_checksums_verified']}")
    return summary


if __name__ == "__main__":
    run_etl()
