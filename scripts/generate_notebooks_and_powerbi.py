"""
FinGuard India 360 — Generate 6 Domain EDA Jupyter Notebooks & Complete Power BI 8-Page Suite.

1. Creates valid, reproducible `.ipynb` notebooks across all 6 domains in `notebooks/`:
   - `banking_analysis/01_official_indian_banking_fraud_eda.ipynb`
   - `upi_analysis/02_official_and_synthetic_upi_payments_eda.ipynb`
   - `fraud_detection/03_synthetic_fraud_modeling_and_shap.ipynb`
   - `credit_risk/04_official_rbi_npa_and_credit_risk_eda.ipynb`
   - `customer_segmentation/05_synthetic_customer_segmentation_pca.ipynb`
   - `forecasting/06_official_rbi_financial_forecasting.ipynb`
2. Exports Power BI-ready cleaned CSV/Parquet files, `powerbi/FinGuard_India_360_Theme.json`,
   `powerbi/DAX_Measures.dax`, and `powerbi/POWERBI_8_PAGE_SPECIFICATION.md`.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import duckdb
import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "processed" / "finguard_india.duckdb"
NB_DIR = ROOT / "notebooks"
PBI_DIR = ROOT / "powerbi"
PBI_EXPORTS = PBI_DIR / "exports"


def make_notebook(title: str, intro_md: str, cells_code: list[tuple[str, str]], out_path: Path) -> None:
    nb = nbf.v4.new_notebook()
    nb.cells.append(nbf.v4.new_markdown_cell(f"# {title}\n\n{intro_md}"))
    for md, code in cells_code:
        if md:
            nb.cells.append(nbf.v4.new_markdown_cell(md))
        nb.cells.append(nbf.v4.new_code_cell(code.strip()))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        nbf.write(nb, f)


def generate_notebooks() -> None:
    make_notebook(
        "01 — Official Indian Banking Fraud EDA (RBI & Parliament)",
        "Analyzes real published RBI fraud tables (FY 2004-05 to H1 FY 2025-26) and Rajya Sabha Q18 bank-wise reported fraud across 65 banks. Strictly separates vintages and avoids summing totals with subcategories.",
        [
            ("Setup & Connect to DuckDB (`official` schema)", """
import duckdb, pandas as pd
con = duckdb.connect("../../data/processed/finguard_india.duckdb", read_only=True)
bank_df = con.execute("SELECT * FROM official.parliament_bankwise_reported_fraud").fetchdf()
op_df = con.execute("SELECT * FROM official.rbi_fraud_by_operation_2004_2025").fetchdf()
print("Bank-wise rows:", len(bank_df), "| Unique banks:", bank_df['bank_name_as_reported'].nunique())
print("Operation rows:", len(op_df), "| Full years:", op_df[op_df['is_full_year']==1]['financial_year'].nunique())
"""),
            ("Top 10 Banks by Cumulative Reported Fraud Amount (FY 2022-23 to FY 2024-25)", """
top_banks = bank_df.groupby(['bank_name_as_reported', 'source_annex'], as_index=False).agg(
    total_cases=('fraud_count', 'sum'),
    total_amount_crore=('amount_involved_inr_crore', 'sum')
).sort_values('total_amount_crore', ascending=False)
display(top_banks.head(10))
"""),
            ("Historical Fraud Trend by Operation (Full Years Only, Excluding Total Row)", """
hist = op_df[(op_df['is_full_year'] == 1) & (op_df['is_total_row'] == False)]
pivot = hist.pivot_table(index='financial_year', columns='operation', values='amount_involved_inr_crore', aggfunc='sum')
display(pivot.tail(10))
"""),
        ],
        NB_DIR / "banking_analysis" / "01_official_indian_banking_fraud_eda.ipynb",
    )

    make_notebook(
        "02 — Official RBI Digital Payments & Synthetic UPI 2024 EDA",
        "Strict separation between Official RBI Payment System Indicators (UPI, NEFT, IMPS, RTGS, Cards) and the Synthetic Kaggle CC0 UPI 2024 dataset (250,000 simulated transactions).",
        [
            ("Official RBI Monthly Payment Systems (Latest Vintage)", """
import duckdb, pandas as pd
con = duckdb.connect("../../data/processed/finguard_india.duckdb", read_only=True)
pay_m = con.execute("SELECT * FROM official.rbi_payment_system_monthly_latest ORDER BY month, payment_system").fetchdf()
upi_m = pay_m[pay_m['payment_system'] == 'UPI']
print(f"Official UPI months: {len(upi_m)} ({upi_m['month'].min()} to {upi_m['month'].max()})")
display(upi_m.tail(6))
"""),
            ("Synthetic UPI 2024 Transaction Behaviour (Explicitly Labeled Synthetic)", """
upi_syn = con.execute('''
    SELECT transaction_type, COUNT(*) AS txns, ROUND(AVG(amount_inr), 2) AS avg_inr,
           SUM(fraud_flag) AS synthetic_frauds, ROUND(AVG(fraud_flag)*100, 4) AS fraud_rate_pct
    FROM synthetic.upi_transactions_2024
    GROUP BY transaction_type ORDER BY txns DESC
''').fetchdf()
display(upi_syn)
"""),
        ],
        NB_DIR / "upi_analysis" / "02_official_and_synthetic_upi_payments_eda.ipynb",
    )

    make_notebook(
        "03 — Synthetic Fraud Detection Modeling, Anomaly Detection & SHAP XAI",
        "Loads verified held-out temporal test results from `reports/ml_model_comparison.json` for both independent synthetic datasets (`indian_banking_transactions` and `upi_transactions_2024`). Documents leakage prevention (`transaction_status` excluded).",
        [
            ("Inspect Trained Model Comparison & Leakage Checks", """
import json, pandas as pd
reg = json.loads(open("../../reports/ml_model_comparison.json").read())
for ds, info in reg['datasets'].items():
    print(f"=== {ds} (Best: {info['best_model']}) ===")
    print("Excluded post-txn leakage cols:", info['leakage_checks']['excluded_post_transaction_columns'])
    df_m = pd.DataFrame(info['models'])[['model_name', 'model_type', 'pr_auc', 'roc_auc', 'f1_score', 'precision', 'recall', 'optimal_threshold']]
    display(df_m)
"""),
            ("Global SHAP Feature Importance", """
for ds, info in reg['datasets'].items():
    print(f"--- Top Global SHAP Drivers ({ds}) ---")
    display(pd.DataFrame(info['global_shap_importance']).head(10))
"""),
        ],
        NB_DIR / "fraud_detection" / "03_synthetic_fraud_modeling_and_shap.ipynb",
    )

    make_notebook(
        "04 — Official RBI Credit Risk, NPA & Asset Quality Analysis",
        "Portfolio-level credit risk analytics using Official RBI Table 50 (FY 2013-14 to FY 2024-25 provisional) and Table IV.9 NPA movements (Additions, Recoveries, Upgradations, Write-offs). No individual borrower default labels are manufactured.",
        [
            ("Scheduled Commercial Banks & Bank-Group NPA Trajectory", """
import duckdb, pandas as pd
con = duckdb.connect("../../data/processed/finguard_india.duckdb", read_only=True)
npa = con.execute("SELECT * FROM official.rbi_npa_and_advances_by_bank_group ORDER BY bank_group, fy_start_year").fetchdf()
display(npa[npa['bank_group'] == 'Scheduled Commercial Banks'][['financial_year','gross_advances_inr_crore','gross_npa_inr_crore','gross_npa_pct_gross_advances','net_npa_pct_net_advances','provision_coverage_proxy_pct']])
"""),
            ("FY 2024-25 NPA Movement Waterfall (Table IV.9)", """
mov = con.execute("SELECT * FROM official.rbi_npa_movement_writeoffs_recovery WHERE section = 'Gross NPAs'").fetchdf()
display(mov.pivot(index='bank_group', columns='metric', values='value'))
"""),
        ],
        NB_DIR / "credit_risk" / "04_official_rbi_npa_and_credit_risk_eda.ipynb",
    )

    make_notebook(
        "05 — Synthetic Indian Customer Segmentation & PCA Clustering",
        "Uses derived `synthetic.customer_profiles` (79,916 unique simulated customers from `indian_banking_transactions`). Applies K-Means, Hierarchical Ward, Silhouette/Elbow evaluation, and 2D PCA with neutral descriptive labels.",
        [
            ("Load Measured Cluster Profiles & Elbow/Silhouette Curve", """
import json, pandas as pd
seg = json.loads(open("../../reports/customer_segmentation_results.json").read())
print(f"Customers: {seg['total_customers']:,} | Chosen K={seg['chosen_k']} | K-Means Silhouette={seg['kmeans_silhouette_score']} | Ward={seg['hierarchical_ward_silhouette_sample']}")
display(pd.DataFrame(seg['segments']))
display(pd.DataFrame(seg['elbow_silhouette_curve']))
"""),
        ],
        NB_DIR / "customer_segmentation" / "05_synthetic_customer_segmentation_pca.ipynb",
    )

    make_notebook(
        "06 — Official RBI Financial Time-Series Forecasting & Rolling Backtests",
        "Evaluates Naive, Moving Average, Exponential Smoothing, ARIMA, and SARIMA via rolling-origin backtesting on Official RBI UPI volume/value, CPFIR domestic payment fraud, and SCB Gross NPA ratio.",
        [
            ("Inspect Rolling Backtest Comparisons & Forecast Intervals", """
import json, pandas as pd
fc = json.loads(open("../../reports/financial_forecasting_results.json").read())
for key, s in fc['series'].items():
    print(f"=== {s['title']} (Best: {s['best_model']}) ===")
    display(pd.DataFrame(s['backtest_comparison']))
    display(pd.DataFrame(s['forecast']))
"""),
        ],
        NB_DIR / "forecasting" / "06_official_rbi_financial_forecasting.ipynb",
    )
    print("Generated 6 domain Jupyter notebooks in notebooks/.")


def generate_powerbi_suite() -> None:
    PBI_EXPORTS.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH), read_only=True)

    # Export clean Power BI tables (strictly prefixed official_ vs synthetic_)
    official_tables = [
        "parliament_bankwise_reported_fraud",
        "rbi_domestic_payment_fraud_monthly",
        "rbi_fraud_by_bank_group_annual_reports",
        "rbi_fraud_by_operation_2004_2025",
        "rbi_npa_and_advances_by_bank_group",
        "rbi_npa_movement_writeoffs_recovery",
        "rbi_payment_system_annual",
        "rbi_payment_system_monthly_latest",
    ]
    for tbl in official_tables:
        con.execute(f"COPY official.{tbl} TO '{(PBI_EXPORTS / f'official_{tbl}.csv').as_posix()}' (HEADER, DELIMITER ',');")

    # Export aggregated synthetic BI marts (fast for Power BI Desktop on 16GB RAM)
    con.execute(f"COPY synthetic.v_state_upi_summary TO '{(PBI_EXPORTS / 'synthetic_state_upi_summary.csv').as_posix()}' (HEADER, DELIMITER ',');")
    con.execute(f"COPY synthetic.v_state_banking_summary TO '{(PBI_EXPORTS / 'synthetic_state_banking_summary.csv').as_posix()}' (HEADER, DELIMITER ',');")
    con.execute(f"COPY synthetic.model_evaluations TO '{(PBI_EXPORTS / 'synthetic_model_evaluations.csv').as_posix()}' (HEADER, DELIMITER ',');")
    con.close()

    # Copy forecasts & segments into Power BI exports
    for fname in ("customer_segments_summary.csv", "financial_forecasts.csv"):
        src = ROOT / "data" / "exports" / fname
        if src.exists():
            shutil.copy2(src, PBI_EXPORTS / fname)

    # Custom Power BI Theme JSON matching FinGuard India 360 design palette
    theme = {
        "name": "FinGuard India 360 Dark Enterprise",
        "dataColors": ["#38BDF8", "#14B8A6", "#818CF8", "#22C55E", "#F59E0B", "#EF4444", "#A855F7", "#EC4899"],
        "background": "#080F1C",
        "foreground": "#F8FAFC",
        "tableAccent": "#38BDF8",
        "good": "#22C55E",
        "neutral": "#F59E0B",
        "bad": "#EF4444",
        "visualStyles": {
            "*": {
                "*": {
                    "background": [{"color": {"solid": {"color": "#111F33"}}}],
                    "border": [{"show": True, "color": {"solid": {"color": "#1E293B"}}, "radius": 8}],
                    "title": [{"fontColor": {"solid": {"color": "#F8FAFC"}}, "fontFamily": "Segoe UI Semibold"}],
                }
            }
        },
    }
    (PBI_DIR / "FinGuard_India_360_Theme.json").write_text(json.dumps(theme, indent=2), encoding="utf-8")

    dax = """// ============================================================================
// FinGuard India 360 — Power BI DAX Measures Library
// Strictly separates Official RBI/Parliament metrics from Synthetic metrics.
// ============================================================================

// --- 1. OFFICIAL BANKING FRAUD (Parliament & RBI) ---
Official_Bank_Fraud_Cases =
    SUM(official_parliament_bankwise_reported_fraud[fraud_count])

Official_Bank_Fraud_Amount_Cr =
    SUM(official_parliament_bankwise_reported_fraud[amount_involved_inr_crore])

Official_Avg_Amount_Per_Case_Cr =
    DIVIDE([Official_Bank_Fraud_Amount_Cr], [Official_Bank_Fraud_Cases], 0)

Official_FullYear_Operation_Fraud_Cr =
    CALCULATE(
        SUM(official_rbi_fraud_by_operation_2004_2025[amount_involved_inr_crore]),
        official_rbi_fraud_by_operation_2004_2025[is_total_row] = FALSE(),
        official_rbi_fraud_by_operation_2004_2025[is_full_year] = 1
    )

// --- 2. OFFICIAL RBI DIGITAL PAYMENTS (UPI, NEFT, IMPS, RTGS, Cards) ---
Official_UPI_Volume_Lakh =
    CALCULATE(
        SUM(official_rbi_payment_system_monthly_latest[volume_lakh]),
        official_rbi_payment_system_monthly_latest[payment_system] = "UPI"
    )

Official_UPI_Value_Cr =
    CALCULATE(
        SUM(official_rbi_payment_system_monthly_latest[value_inr_crore]),
        official_rbi_payment_system_monthly_latest[payment_system] = "UPI"
    )

Official_UPI_ATV_INR =
    DIVIDE([Official_UPI_Value_Cr], [Official_UPI_Volume_Lakh], 0) * 100

Official_Payment_Channels_Excl_Total_Cr =
    CALCULATE(
        SUM(official_rbi_payment_system_monthly_latest[value_inr_crore]),
        official_rbi_payment_system_monthly_latest[is_aggregate_row] = FALSE()
    )

// --- 3. OFFICIAL RBI NPA & CREDIT RISK (SCBs / Bank Groups) ---
Official_SCB_Gross_NPA_Cr =
    CALCULATE(
        SUM(official_rbi_npa_and_advances_by_bank_group[gross_npa_inr_crore]),
        official_rbi_npa_and_advances_by_bank_group[bank_group] = "Scheduled Commercial Banks"
    )

Official_SCB_Gross_NPA_Ratio_Pct =
    CALCULATE(
        AVERAGE(official_rbi_npa_and_advances_by_bank_group[gross_npa_pct_gross_advances]),
        official_rbi_npa_and_advances_by_bank_group[bank_group] = "Scheduled Commercial Banks"
    )

Official_SCB_Net_NPA_Ratio_Pct =
    CALCULATE(
        AVERAGE(official_rbi_npa_and_advances_by_bank_group[net_npa_pct_net_advances]),
        official_rbi_npa_and_advances_by_bank_group[bank_group] = "Scheduled Commercial Banks"
    )

Official_SCB_Provision_Coverage_Proxy_Pct =
    CALCULATE(
        AVERAGE(official_rbi_npa_and_advances_by_bank_group[provision_coverage_proxy_pct]),
        official_rbi_npa_and_advances_by_bank_group[bank_group] = "Scheduled Commercial Banks"
    )

// --- 4. SYNTHETIC TRANSACTION ANALYTICS (EXPLICITLY LABELED SYNTHETIC) ---
Synthetic_UPI_Total_Txns =
    SUM(synthetic_state_upi_summary[txn_count])

Synthetic_UPI_Fraud_Rate_Pct =
    DIVIDE(SUM(synthetic_state_upi_summary[synthetic_fraud_count]), [Synthetic_UPI_Total_Txns], 0) * 100

Synthetic_Banking_Total_Txns =
    SUM(synthetic_state_banking_summary[txn_count])

Synthetic_Banking_Fraud_Rate_Pct =
    DIVIDE(SUM(synthetic_state_banking_summary[synthetic_fraud_count]), [Synthetic_Banking_Total_Txns], 0) * 100

Synthetic_Best_Model_PR_AUC =
    MAX(synthetic_model_evaluations[pr_auc])
"""
    (PBI_DIR / "DAX_Measures.dax").write_text(dax, encoding="utf-8")

    spec_md = """# FinGuard India 360 — Power BI 8-Page Report Specification & Desktop Setup Guide

> **Platform Limitation Disclosure**: Native binary `.pbix` creation is not supported in a headless Linux environment without Power BI Desktop. All cleaned Power BI-ready datasets (`powerbi/exports/*.csv`), MySQL 8 views (`database/views/04_mysql_views.sql`), DAX measures (`powerbi/DAX_Measures.dax`), and the custom dark fintech theme (`powerbi/FinGuard_India_360_Theme.json`) are provided for direct, reproducible import into Power BI Desktop on Windows.

## Quick Setup in Power BI Desktop (Windows)
1. Open **Power BI Desktop** → **View** → **Themes** → **Browse for themes** → select `powerbi/FinGuard_India_360_Theme.json`.
2. **Home** → **Get Data** → **Folder** (or **Text/CSV**) → point to `powerbi/exports/` and load all 13 CSV tables (or connect directly to MySQL 8 views in `finguard_official` and `finguard_synthetic`).
3. **Model View** — Keep Official and Synthetic tables in separate display folders (`Official RBI & Parliament` vs `Synthetic Kaggle CC0`). Create a shared `Dim_FinancialYear` table ONLY for Official tables where FY semantics match; NEVER link synthetic transaction tables to official RBI tables on arbitrary IDs.
4. Create a `_Measures` table and paste the measures from `powerbi/DAX_Measures.dax`.

## 8-Page Report Blueprint

| Page # | Page Title | Primary Data Sources | Key Visuals & Slicers |
|---:|---|---|---|
| 1 | **Indian Banking Executive Overview** | `official_parliament_bankwise_reported_fraud`, `official_rbi_npa_and_advances_by_bank_group`, `official_rbi_payment_system_monthly_latest` | 6 KPI Cards (Banks Analyzed, Fraud Cases, Fraud Amount Cr, SCB Gross/Net NPA %, UPI Volume/Value), Dual-axis NPA trend, UPI monthly area chart, FY & Bank Group slicers. |
| 2 | **Bank-wise Fraud Analysis** | `official_parliament_bankwise_reported_fraud`, `official_rbi_fraud_by_operation_2004_2025` | Top-15 Banks horizontal bar, Annex-1 vs Annex-2 stacked column, 21-year Fraud by Operation stacked area (filtered `is_total_row=FALSE`, `is_full_year=1`), Bank & FY slicers. |
| 3 | **UPI and Digital Payment Intelligence** | `official_rbi_payment_system_monthly_latest`, `official_rbi_payment_system_annual`, `official_rbi_domestic_payment_fraud_monthly` | Monthly UPI Volume vs Value combo chart, Channel share donut (filtered `is_aggregate_row=FALSE`), ATV by channel bar, CPFIR domestic fraud bps trend with July 2024 regime annotation. |
| 4 | **NPA and Credit Risk Analysis** | `official_rbi_npa_and_advances_by_bank_group`, `official_rbi_npa_movement_writeoffs_recovery` | Gross vs Net NPA % multi-line by bank group, FY24-25 NPA Waterfall (Opening → Additions → Recovered/Upgrades/Write-offs → Closing), Provision Coverage Proxy gauge. |
| 5 | **State-wise Synthetic Transaction Analysis** | `synthetic_state_upi_summary`, `synthetic_state_banking_summary` | **SYNTHETIC DATA BANNER**, Filled Map of India (Location = `state`), State-wise volume & simulated fraud rate table, Maharashtra bookmark drill-down. |
| 6 | **Customer Segmentation** | `customer_segments_summary` | **SYNTHETIC DATA BANNER**, Segment share donut, Avg Spend vs Avg Balance bubble chart, Credit Score & Loan Penetration clustered bar. |
| 7 | **Fraud Detection Model Performance** | `synthetic_model_evaluations` | **SYNTHETIC DATA BANNER**, PR-AUC & ROC-AUC grouped bar across 7 models per dataset, Latency vs PR-AUC scatter, Dataset slicer (`indian_banking_transactions` vs `upi_transactions_2024`). |
| 8 | **Financial Forecasting** | `financial_forecasts` | Line chart with `Actual` solid line vs `Forecast` dashed line, shaded 80%/95% error bands (`lower_95`, `upper_95`), Series selector slicer (UPI Volume, UPI Value, CPFIR Fraud, SCB GNPA). |
"""
    (PBI_DIR / "POWERBI_8_PAGE_SPECIFICATION.md").write_text(spec_md, encoding="utf-8")
    print(f"Generated Power BI 8-page suite & {len(list(PBI_EXPORTS.glob('*.csv')))} clean CSV exports in powerbi/.")


if __name__ == "__main__":
    generate_notebooks()
    generate_powerbi_suite()
