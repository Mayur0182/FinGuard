# FinGuard India 360 — Banking Fraud, Credit Risk & Customer Intelligence Platform

**FinGuard India 360** is a reproducible, end-to-end Indian financial intelligence platform combining **real published Reserve Bank of India (RBI) & Parliament of India statistics** with **explicitly separated synthetic Indian transaction datasets** (800,000 simulated records). Engineered to run smoothly on an **Intel Core i5 (11th Gen), 16 GB RAM, CPU-only laptop**.

---

## Mandatory Data Integrity & Separation Guarantees
- **Zero Fabricated Data**: Every KPI, SQL output, statistical p-value, forecast, and ML metric originates strictly from the supplied datasets.
- **Strict Official vs. Synthetic Isolation**: Real RBI/Parliament tables reside in `official` (`finguard_official`), while synthetic Kaggle CC0 transactions reside in `synthetic` (`finguard_synthetic`). Never joined on arbitrary customer IDs.
- **Accurate Indian Conventions**: Indian Financial Years (April–March), INR rupees vs. lakh vs. crore vs. basis points (`ATV = (value_crore / volume_lakh) * 100`), no double-counting of `Total` with component rows, and separate handling of RBI annual report vintages (`2023-24` vs `2025-26`).
- **Domain Boundaries**: Reported fraud `amount_involved` is not net financial loss; aggregate NPAs are not individual borrower default labels; hypothetical Expected Loss (`EL = PD × LGD × EAD`) is strictly educational and never for real lending decisions.

---

## Verified Dataset Inventory (12 / 12 SHA-256 Checksums Verified)

| Scope | Dataset | Rows | Cols | Source / License |
|---|---|---:|---:|---|
| **Official** | `parliament_bankwise_reported_fraud.csv` | 195 | 8 | Rajya Sabha Starred Q18 (22 Jul 2025), 65 banks |
| **Official** | `rbi_fraud_by_operation_2004_2025.csv` | 264 | 8 | RBI Publications (FY 2004-05 to H1 FY 2025-26) |
| **Official** | `rbi_fraud_by_bank_group_annual_reports.csv` | 48 | 7 | RBI Annual Reports 2023-24 & 2025-26 Vintages |
| **Official** | `rbi_fraud_by_operation_annual_reports.csv` | 66 | 7 | RBI Annual Reports 2023-24 & 2025-26 Vintages |
| **Official** | `rbi_npa_and_advances_by_bank_group.csv` | 55 | 10 | RBI Handbook Table 50 (FY 2013-14 to FY 2024-25 prov.) |
| **Official** | `rbi_npa_movement_writeoffs_recovery.csv` | 70 | 5 | RBI Table IV.9 (Opening, Additions, Recovery, Write-offs) |
| **Official** | `rbi_domestic_payment_fraud_monthly.csv` | 51 | 5 | RBI CPFIR Monthly Domestic Payment Fraud (Sep 2022–Nov 2026) |
| **Official** | `rbi_payment_system_annual.csv` | 115 | 4 | RBI Handbook Table 58 (FY 2021-22 to FY 2025-26) |
| **Official** | `rbi_payment_system_monthly_latest.csv` | 288 | 6 | RBI Payment System Indicators (Latest Vintage) |
| **Official** | `rbi_payment_system_monthly_vintages.csv` | 576 | 6 | RBI Payment System Indicators (24 Snapshots) |
| **Synthetic** | `indian_banking_transactions.csv` | 550,000 | 20 | Kaggle CC0 (2019–2024; 4,873 fraud; 79,916 customers) |
| **Synthetic** | `upi_transactions_2024.csv` | 250,000 | 17 | Kaggle CC0 (2024; 480 fraud) |

---

## Executed & Verified Analytical Results

### 1. SQL Analytics (`database/queries/05_analytical_queries_60plus.sql`)
- **62 / 62 analytical SQL queries** executed and verified with 0 errors against DuckDB (`official` & `synthetic` schemas) and exported in MySQL 8 syntax (covering JOINs, CTEs, Recursive CTEs, Window functions `RANK`/`DENSE_RANK`/`LAG`/`NTILE`, moving averages, Pareto concentration, vintage revision audits, and Maharashtra drill-downs).

### 2. Leakage-Free Fraud ML, Anomaly Detection, SHAP & MLflow (`src/models/train_fraud_models.py`)
- Strict chronological 80/20 temporal split; post-transaction `transaction_status` excluded; preprocessing fit on training data only; logged to MLflow (`models/mlflow.db`).
- **Synthetic Indian Banking (550K; Test Base Rate = 0.897%)**: Best supervised model **LightGBM** (`PR-AUC = 0.0182` [~2.03x base rate], `ROC-AUC = 0.5307`, `F1 = 0.0796`), Random Forest (`PR-AUC = 0.0169`), Isolation Forest (`ROC-AUC = 0.5448`).
- **Synthetic UPI 2024 (250K; Test Base Rate = 0.192%)**: Best supervised model **Random Forest** (`PR-AUC = 0.0038` [~1.98x base rate], `ROC-AUC = 0.5134`), Decision Tree (`ROC-AUC = 0.5457`).
- *Scientific Finding*: Once post-transaction leakage is prevented, both synthetic Kaggle datasets exhibit weak pre-transaction signal—reported honestly rather than inflating metrics.

### 3. Customer Segmentation (`src/models/customer_segmentation.py`)
- Segmented **79,916 unique simulated customers** derived from `indian_banking_transactions` into **3 neutral segments** (K-Means Silhouette = `0.2252` vs. Ward Hierarchical = `0.1776`) with 2D PCA visualization.

### 4. Official RBI Financial Forecasting (`src/models/financial_forecasting.py`)
- Rolling-origin backtested forecasts with 80% & 95% uncertainty intervals:
  - **UPI Monthly Volume (lakh)**: Best = Exponential Smoothing (`MAPE = 0.59%`, `RMSE = 2,024.67`)
  - **UPI Monthly Value (INR Cr)**: Best = Exponential Smoothing (`MAPE = 1.46%`, `RMSE = 54,675.74`)
  - **CPFIR Fraud Volume (lakh)**: Best = SARIMA (`MAPE = 8.54%`, `RMSE = 0.434`)
  - **CPFIR Fraud Value (INR Cr)**: Best = Naive (`MAPE = 9.50%`, `RMSE = 64.27`)
  - **SCB Gross NPA Ratio (%)**: Best = Exponential Smoothing (`MAE = 0.573 pp`, `RMSE = 0.747 pp`)

### 5. Statistical Research (`reports/STATISTICAL_RESEARCH_REPORT.md`)
- **9 formal hypothesis tests** (Mann-Whitney U, Welch's t-test, Chi-Square + Cramér's V, Kruskal-Wallis + ANOVA, Spearman/Pearson correlation) across both official RBI tables and synthetic transaction datasets.

---

## Repository Structure
See `docs/ARCHITECTURE_AND_ER_DIAGRAM.md`, `docs/DATA_DICTIONARY.md`, `docs/WINDOWS_POWERSHELL_AND_DEPLOYMENT.md`, `docs/PORTFOLIO_CASE_STUDY_LINKEDIN_RESUME.md`, and `powerbi/POWERBI_8_PAGE_SPECIFICATION.md`.

## Transparent Technical Limitations
1. **Power BI `.pbix` Binary**: Native `.pbix` files require Windows Power BI Desktop; this repository provides 13 cleaned Power BI CSV exports (`powerbi/exports/`), MySQL 8 views, `DAX_Measures.dax`, `FinGuard_India_360_Theme.json`, and an 8-page build specification.
2. **MySQL 8 Live Execution**: MySQL Server was not running in the build sandbox; all SQL DDL, indexes, views, and 62 analytical queries were generated in MySQL 8 syntax and verified programmatically against DuckDB.
3. **Headless Browser Screenshots**: Headless Chromium hit a container `zygote` restriction in the Linux sandbox; data-rendered SHAP summary plots are included in `reports/`, and a 1-command Windows PowerShell screenshot capture script is provided in `docs/WINDOWS_POWERSHELL_AND_DEPLOYMENT.md`.
4. **Optional Datasets**: Authorized L&T Vehicle Loan Default and Global Findex India files are not included due to redistribution terms; the architecture cleanly supports adding them as separate analytical modules.
