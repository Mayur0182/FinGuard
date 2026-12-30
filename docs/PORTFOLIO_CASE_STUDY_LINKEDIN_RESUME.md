# FinGuard India 360 — Portfolio Case Study, LinkedIn Description & Resume Bullets

> All metrics below are **100% measured** from executed pipelines on the verified Official RBI/Parliament datasets (1,728 rows across 10 tables) and Synthetic Kaggle CC0 Indian datasets (800,000 rows across 2 tables). Zero fabricated accuracy figures or business savings claims.

---

## 1. Portfolio Case Study

### Business & Technical Challenge
Indian banking analytics often suffers from two failure modes: mixing macro regulatory aggregates with synthetic transaction simulations, or reporting inflated fraud-model accuracy caused by post-transaction data leakage (`transaction_status`). **FinGuard India 360** solves both by building a dual-schema, end-to-end Indian financial intelligence platform that pairs real RBI/Parliament banking statistics (65 banks, 21 years of fraud categories, 12 years of NPA & advances, 36–51 months of UPI/payment & CPFIR fraud data) with strictly isolated synthetic transaction datasets (550,000 banking transactions + 250,000 UPI 2024 transactions).

### Engineering & Analytical Execution
- **Automated ETL & Data Governance**: Verified 12/12 SHA-256 source checksums, standardized Indian Financial Years (April–March) and units (INR, lakh, crore, bps), converted datasets to Apache Parquet, and loaded a dual-schema DuckDB database (`official` vs `synthetic`) alongside MySQL 8 DDL, indexes, and views.
- **SQL & Statistical Rigor**: Authored and verified **62 analytical SQL queries** (CTEs, Recursive CTEs, Window functions `LAG`/`RANK`/`DENSE_RANK`/`NTILE`, moving averages, vintage revision audits) and **9 statistical hypothesis tests** (Mann-Whitney U, Welch's t-test, Chi-Square with Cramér's V, Kruskal-Wallis/ANOVA, Spearman correlation).
- **Leakage-Free ML, SHAP XAI & MLflow**: Trained 14 models (5 supervised + 2 anomaly detection per synthetic dataset) using strict chronological 80/20 temporal splits while explicitly excluding post-transaction `transaction_status`. On held-out synthetic tests, LightGBM achieved **PR-AUC 0.0182** (~2.03x base rate 0.897%) on 550K banking transactions, and Random Forest achieved **PR-AUC 0.0038** (~1.98x base rate 0.192%) on 250K UPI transactions—honestly demonstrating weak pre-transaction signal in synthetic labels once leakage is prevented. Logged all runs to MLflow SQLite and generated TreeSHAP global/local explanations and PSI drift metrics.
- **Customer Segmentation & Official RBI Forecasting**: Clustered **79,916 simulated customers** using K-Means (Silhouette 0.2252 vs Ward Hierarchical 0.1776) and 2D PCA with neutral descriptive labels. Built rolling-origin backtested time-series forecasts across 5 official RBI series, achieving **0.59% MAPE** on monthly UPI volume and **1.46% MAPE** on monthly UPI value with Exponential Smoothing, and **8.54% MAPE** on CPFIR fraud volume with SARIMA.
- **Full-Stack & BI Delivery**: Built a 16-module enterprise fintech React + TypeScript + Tailwind CSS + Recharts SPA backed by FastAPI (18+ documented OpenAPI endpoints, live ML inference, CSV exports), 6 domain Jupyter notebooks, 9/9 passing Pytest tests, and an 8-page Power BI specification with 13 clean CSV exports, DAX measures, and a custom dark theme JSON.

---

## 2. LinkedIn Project Description (Ready to Post)

Built **FinGuard India 360** — an end-to-end Indian Banking Fraud, Credit Risk, Digital Payments & Customer Intelligence Platform combining real published **RBI & Parliament of India** statistics with explicitly separated synthetic Indian transaction datasets (800,000 simulated transactions).

What I engineered and validated:
- **Data Engineering & Governance**: Automated Python ETL with 12/12 SHA-256 checksum verification, Indian FY (Apr–Mar) & unit normalization (INR/Lakh/Crore/bps), Apache Parquet storage, dual-schema DuckDB + MySQL 8 DDL, and **62 verified analytical SQL queries** (CTEs, Recursive CTEs, Window functions, vintage revision audits).
- **Leakage-Free Fraud ML & Explainable AI**: Trained 14 supervised & anomaly models (Logistic Regression, Decision Tree, Random Forest, XGBoost, LightGBM, Isolation Forest, LOF) using chronological 80/20 temporal splits, excluding post-transaction leakage (`transaction_status`), tracked in **MLflow**, with **SHAP** global/local explanations and train-vs-test **PSI drift** monitoring.
- **Official RBI Forecasting & Credit Risk**: Rolling-origin backtested forecasts across 5 official RBI series (Exponential Smoothing achieving **0.59% MAPE** on monthly UPI volume and **1.46% MAPE** on UPI value; SARIMA achieving **8.54% MAPE** on CPFIR fraud volume) plus RBI Table 50/IV.9 NPA analytics and a hypothetical Expected Loss (`EL = PD × LGD × EAD`) simulator.
- **Customer Segmentation & Statistical Research**: Segmented **79,916 simulated customers** (K-Means, Ward Hierarchical, 2D PCA) and executed **9 hypothesis tests** (Mann-Whitney U, Welch's t-test, Chi-Square, Kruskal-Wallis, Spearman).
- **Full-Stack & BI**: FastAPI REST backend (OpenAPI + live ML inference + CSV exports), 16-module React/TypeScript/Tailwind/Recharts fintech dashboard, 6 Jupyter notebooks, 8-page Power BI suite (DAX + custom theme), Docker Compose, and 9/9 passing Pytest tests—all optimized to run on a CPU-only Intel i5 / 16 GB RAM laptop.

#DataScience #DataAnalytics #MachineLearning #IndianBanking #RBI #UPI #FastAPI #React #PowerBI #SQL #MLflow #SHAP #FinTech

---

## 3. Resume-Ready Project Descriptions (Measured Results Only)

### Data Scientist / Machine Learning Engineer Version
- **FinGuard India 360 — Banking Fraud, Credit Risk & Customer Intelligence Platform** *(Python, DuckDB, MySQL 8, Scikit-learn, XGBoost, LightGBM, SHAP, MLflow, Statsmodels, FastAPI, React)*
  - Engineered a dual-schema financial intelligence pipeline processing 10 official RBI/Parliament tables (65 banks, 21-year fraud history, 12-year NPA trends) and 800,000 strictly isolated synthetic Indian banking/UPI transactions with 100% SHA-256 checksum validation and Parquet storage.
  - Built leakage-free chronological 80/20 fraud classification and anomaly detection pipelines (14 models across 2 datasets) excluding post-transaction fields, tracked in MLflow with TreeSHAP explanations and PSI drift checks (achieving ~2.0x base-rate PR-AUC lift on held-out synthetic splits).
  - Developed rolling-origin backtested RBI time-series forecasts (0.59% MAPE on monthly UPI volume; 1.46% MAPE on UPI value via Exponential Smoothing; 8.54% MAPE on CPFIR fraud volume via SARIMA) and segmented 79,916 simulated customers via K-Means and 2D PCA.
  - Deployed a FastAPI REST API (live model inference, OpenAPI docs, CSV exports) powering a 16-module React/TypeScript/Tailwind dashboard, verified with 9/9 passing Pytest integration tests.

### Data Analyst / Business Intelligence Analyst Version
- **FinGuard India 360 — Indian Banking, Digital Payments & NPA Analytics Suite** *(SQL, MySQL 8, DuckDB, Power BI, DAX, Python, SciPy, FastAPI, React)*
  - Authored and verified **62 analytical SQL queries** (CTEs, Recursive CTEs, Window functions, vintage revision audits, Pareto concentration) across separate `finguard_official` and `finguard_synthetic` schemas covering RBI bank-wise fraud, Table 50/IV.9 NPA waterfalls, and UPI/NEFT/IMPS/RTGS growth.
  - Conducted **9 parametric and nonparametric statistical tests** (Mann-Whitney U, Chi-Square with Cramér's V, Kruskal-Wallis, Spearman) documenting RBI's July 2024 CPFIR reporting regime shift and PSB vs PVB asset-quality convergence.
  - Delivered an 8-page Power BI reporting specification with 13 cleaned CSV data marts, custom dark theme JSON, and DAX measures library, paired with an interactive React/FastAPI web dashboard and 6 domain EDA Jupyter notebooks.
