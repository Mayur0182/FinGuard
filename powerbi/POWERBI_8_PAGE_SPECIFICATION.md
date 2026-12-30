# FinGuard India 360 — Power BI 8-Page Report Specification & Desktop Setup Guide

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
