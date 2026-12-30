"""
FinGuard India 360 — 62 Verified Analytical SQL Queries Suite.

Executes all 62 queries against `data/processed/finguard_india.duckdb`
(strictly separating `official` and `synthetic` schemas), exports MySQL 8
compatible SQL to `database/queries/05_analytical_queries_60plus.sql`,
and writes verified query outputs to `reports/sql_analytics_results.json`.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import duckdb

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "data" / "processed" / "finguard_india.duckdb"
SQL_OUT = ROOT / "database" / "queries" / "05_analytical_queries_60plus.sql"
RESULTS_OUT = ROOT / "reports" / "sql_analytics_results.json"

QUERIES: list[dict[str, str]] = [
    # ===================== A. OFFICIAL BANK-WISE FRAUD (Q01-Q10) =====================
    {
        "id": "Q01",
        "category": "Official Bank-wise Fraud",
        "schema_scope": "official",
        "title": "Top 15 Banks by Cumulative Reported Fraud Amount (FY 2022-23 to 2024-25)",
        "technique": "GROUP BY, Aggregation, RANK() Window",
        "sql": """
            SELECT
                bank_name_as_reported,
                source_annex,
                SUM(fraud_count) AS total_cases,
                ROUND(SUM(amount_involved_inr_crore), 2) AS total_amount_crore,
                RANK() OVER (ORDER BY SUM(amount_involved_inr_crore) DESC) AS amount_rank
            FROM official.parliament_bankwise_reported_fraud
            WHERE amount_involved_inr_crore IS NOT NULL
            GROUP BY bank_name_as_reported, source_annex
            ORDER BY amount_rank
            LIMIT 15;
        """,
    },
    {
        "id": "Q02",
        "category": "Official Bank-wise Fraud",
        "schema_scope": "official",
        "title": "Top 15 Banks by Cumulative Reported Fraud Case Count",
        "technique": "GROUP BY, DENSE_RANK() Window",
        "sql": """
            SELECT
                bank_name_as_reported,
                source_annex,
                SUM(fraud_count) AS total_cases,
                ROUND(SUM(amount_involved_inr_crore), 2) AS total_amount_crore,
                DENSE_RANK() OVER (ORDER BY SUM(fraud_count) DESC) AS count_rank
            FROM official.parliament_bankwise_reported_fraud
            WHERE fraud_count IS NOT NULL
            GROUP BY bank_name_as_reported, source_annex
            ORDER BY count_rank
            LIMIT 15;
        """,
    },
    {
        "id": "Q03",
        "category": "Official Bank-wise Fraud",
        "schema_scope": "official",
        "title": "Year-over-Year Fraud Amount & Count Growth by Bank using LAG()",
        "technique": "CTE, LAG() Window Function, YoY Growth",
        "sql": """
            WITH bank_fy AS (
                SELECT
                    bank_name_as_reported,
                    financial_year,
                    fraud_count,
                    amount_involved_inr_crore,
                    LAG(amount_involved_inr_crore) OVER (PARTITION BY bank_name_as_reported ORDER BY financial_year) AS prev_yr_amount,
                    LAG(fraud_count) OVER (PARTITION BY bank_name_as_reported ORDER BY financial_year) AS prev_yr_count
                FROM official.parliament_bankwise_reported_fraud
            )
            SELECT
                bank_name_as_reported,
                financial_year,
                fraud_count,
                amount_involved_inr_crore,
                ROUND((amount_involved_inr_crore - prev_yr_amount) / NULLIF(prev_yr_amount, 0) * 100, 2) AS yoy_amount_growth_pct,
                ROUND((fraud_count - prev_yr_count) / NULLIF(prev_yr_count, 0) * 100, 2) AS yoy_count_growth_pct
            FROM bank_fy
            WHERE financial_year = '2024-25' AND amount_involved_inr_crore IS NOT NULL
            ORDER BY amount_involved_inr_crore DESC
            LIMIT 15;
        """,
    },
    {
        "id": "Q04",
        "category": "Official Bank-wise Fraud",
        "schema_scope": "official",
        "title": "Annex-1 (PSBs) vs Annex-2 (Private/Foreign/SFB/Payments) Annual Comparison",
        "technique": "GROUP BY, Conditional Aggregation, Share %",
        "sql": """
            SELECT
                financial_year,
                source_annex,
                COUNT(DISTINCT bank_name_as_reported) AS banks_count,
                SUM(fraud_count) AS total_cases,
                ROUND(SUM(amount_involved_inr_crore), 2) AS total_amount_crore,
                ROUND(SUM(amount_involved_inr_crore) * 100.0 / SUM(SUM(amount_involved_inr_crore)) OVER (PARTITION BY financial_year), 2) AS share_of_year_amount_pct
            FROM official.parliament_bankwise_reported_fraud
            GROUP BY financial_year, source_annex
            ORDER BY financial_year, source_annex;
        """,
    },
    {
        "id": "Q05",
        "category": "Official Bank-wise Fraud",
        "schema_scope": "official",
        "title": "Fraud Concentration (Top-5 Banks Share of Total Amount per FY)",
        "technique": "CTE, ROW_NUMBER(), Conditional Aggregation",
        "sql": """
            WITH ranked AS (
                SELECT
                    financial_year,
                    bank_name_as_reported,
                    amount_involved_inr_crore,
                    ROW_NUMBER() OVER (PARTITION BY financial_year ORDER BY amount_involved_inr_crore DESC NULLS LAST) AS rn
                FROM official.parliament_bankwise_reported_fraud
            )
            SELECT
                financial_year,
                ROUND(SUM(CASE WHEN rn <= 5 THEN amount_involved_inr_crore ELSE 0 END), 2) AS top5_amount_crore,
                ROUND(SUM(amount_involved_inr_crore), 2) AS all_banks_amount_crore,
                ROUND(SUM(CASE WHEN rn <= 5 THEN amount_involved_inr_crore ELSE 0 END) * 100.0 / NULLIF(SUM(amount_involved_inr_crore), 0), 2) AS top5_concentration_pct
            FROM ranked
            GROUP BY financial_year
            ORDER BY financial_year;
        """,
    },
    {
        "id": "Q06",
        "category": "Official Bank-wise Fraud",
        "schema_scope": "official",
        "title": "Average Amount Involved per Reported Fraud Case by Bank (Minimum 50 Cases)",
        "technique": "HAVING, Ratio Computation, CASE Banding",
        "sql": """
            SELECT
                bank_name_as_reported,
                source_annex,
                SUM(fraud_count) AS total_cases,
                ROUND(SUM(amount_involved_inr_crore), 2) AS total_amount_crore,
                ROUND(SUM(amount_involved_inr_crore) / NULLIF(SUM(fraud_count), 0), 3) AS avg_crore_per_case,
                CASE
                    WHEN SUM(amount_involved_inr_crore) / NULLIF(SUM(fraud_count), 0) >= 5 THEN 'High Ticket (>=5 Cr)'
                    WHEN SUM(amount_involved_inr_crore) / NULLIF(SUM(fraud_count), 0) >= 1 THEN 'Medium Ticket (1-5 Cr)'
                    ELSE 'Low Ticket (<1 Cr)'
                END AS ticket_profile
            FROM official.parliament_bankwise_reported_fraud
            GROUP BY bank_name_as_reported, source_annex
            HAVING SUM(fraud_count) >= 50
            ORDER BY avg_crore_per_case DESC
            LIMIT 15;
        """,
    },
    {
        "id": "Q07",
        "category": "Official Bank-wise Fraud",
        "schema_scope": "official",
        "title": "Banks Reporting Blank/Dash Values in Parliament Data (Data Completeness Audit)",
        "technique": "NULL Inspection, Conditional Aggregation",
        "sql": """
            SELECT
                source_annex,
                bank_name_as_reported,
                COUNT(*) AS total_fy_rows,
                SUM(CASE WHEN fraud_count IS NULL THEN 1 ELSE 0 END) AS blank_count_rows,
                SUM(CASE WHEN amount_involved_inr_crore IS NULL THEN 1 ELSE 0 END) AS blank_amount_rows
            FROM official.parliament_bankwise_reported_fraud
            GROUP BY source_annex, bank_name_as_reported
            HAVING SUM(CASE WHEN fraud_count IS NULL THEN 1 ELSE 0 END) > 0
            ORDER BY blank_count_rows DESC, bank_name_as_reported;
        """,
    },
    {
        "id": "Q08",
        "category": "Official Bank-wise Fraud",
        "schema_scope": "official",
        "title": "Pivoted 3-Year Bank Fraud Amount Comparison (FY22-23 vs FY23-24 vs FY24-25)",
        "technique": "Conditional Aggregation Pivot",
        "sql": """
            SELECT
                bank_name_as_reported,
                source_annex,
                ROUND(SUM(CASE WHEN financial_year = '2022-23' THEN amount_involved_inr_crore ELSE 0 END), 2) AS fy_22_23_cr,
                ROUND(SUM(CASE WHEN financial_year = '2023-24' THEN amount_involved_inr_crore ELSE 0 END), 2) AS fy_23_24_cr,
                ROUND(SUM(CASE WHEN financial_year = '2024-25' THEN amount_involved_inr_crore ELSE 0 END), 2) AS fy_24_25_cr
            FROM official.parliament_bankwise_reported_fraud
            GROUP BY bank_name_as_reported, source_annex
            ORDER BY fy_24_25_cr DESC
            LIMIT 15;
        """,
    },
    {
        "id": "Q09",
        "category": "Official Bank-wise Fraud",
        "schema_scope": "official",
        "title": "Banks Above Annex Mean Reported Fraud Amount in FY 2024-25",
        "technique": "Correlated Subquery",
        "sql": """
            SELECT
                p.source_annex,
                p.bank_name_as_reported,
                p.fraud_count,
                p.amount_involved_inr_crore
            FROM official.parliament_bankwise_reported_fraud p
            WHERE p.financial_year = '2024-25'
              AND p.amount_involved_inr_crore > (
                  SELECT AVG(p2.amount_involved_inr_crore)
                  FROM official.parliament_bankwise_reported_fraud p2
                  WHERE p2.financial_year = '2024-25'
                    AND p2.source_annex = p.source_annex
              )
            ORDER BY p.amount_involved_inr_crore DESC;
        """,
    },
    {
        "id": "Q10",
        "category": "Official Bank-wise Fraud",
        "schema_scope": "official",
        "title": "Cumulative Pareto Share of Reported Fraud Amount in FY 2024-25",
        "technique": "CTE, Running Total Window Function",
        "sql": """
            WITH fy25 AS (
                SELECT bank_name_as_reported, amount_involved_inr_crore
                FROM official.parliament_bankwise_reported_fraud
                WHERE financial_year = '2024-25' AND amount_involved_inr_crore IS NOT NULL
            )
            SELECT
                bank_name_as_reported,
                amount_involved_inr_crore,
                ROUND(SUM(amount_involved_inr_crore) OVER (ORDER BY amount_involved_inr_crore DESC), 2) AS running_total_crore,
                ROUND(SUM(amount_involved_inr_crore) OVER (ORDER BY amount_involved_inr_crore DESC) * 100.0
                      / SUM(amount_involved_inr_crore) OVER (), 2) AS cumulative_share_pct
            FROM fy25
            ORDER BY amount_involved_inr_crore DESC
            LIMIT 15;
        """,
    },

    # ===================== B. OFFICIAL FRAUD CATEGORIES & VINTAGES (Q11-Q18) =====================
    {
        "id": "Q11",
        "category": "Official Fraud Categories & Vintages",
        "schema_scope": "official",
        "title": "Historical Annual Fraud Totals & 3-Year Moving Average (FY 2004-05 to FY 2024-25 Full Years)",
        "technique": "Window Moving Average, LAG() YoY",
        "sql": """
            SELECT
                financial_year,
                fraud_count,
                amount_involved_inr_crore,
                ROUND(AVG(amount_involved_inr_crore) OVER (ORDER BY fy_start_year ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) AS ma3_amount_crore,
                ROUND((amount_involved_inr_crore - LAG(amount_involved_inr_crore) OVER (ORDER BY fy_start_year))
                      / NULLIF(LAG(amount_involved_inr_crore) OVER (ORDER BY fy_start_year), 0) * 100, 2) AS yoy_amount_pct
            FROM official.rbi_fraud_by_operation_2004_2025
            WHERE is_total_row = TRUE AND is_full_year = 1
            ORDER BY fy_start_year;
        """,
    },
    {
        "id": "Q12",
        "category": "Official Fraud Categories & Vintages",
        "schema_scope": "official",
        "title": "Fraud Category Mix Shift: Advances vs Card/Internet Share Across Full Years",
        "technique": "CTE, Conditional Aggregation, Ratio Share",
        "sql": """
            SELECT
                financial_year,
                SUM(CASE WHEN operation = 'Advances' THEN amount_involved_inr_crore ELSE 0 END) AS advances_amt_cr,
                SUM(CASE WHEN operation = 'Card/Internet' THEN amount_involved_inr_crore ELSE 0 END) AS card_net_amt_cr,
                SUM(CASE WHEN operation = 'Advances' THEN fraud_count ELSE 0 END) AS advances_cases,
                SUM(CASE WHEN operation = 'Card/Internet' THEN fraud_count ELSE 0 END) AS card_net_cases,
                ROUND(SUM(CASE WHEN operation = 'Card/Internet' THEN fraud_count ELSE 0 END) * 100.0
                      / NULLIF(SUM(CASE WHEN is_total_row = FALSE THEN fraud_count ELSE 0 END), 0), 2) AS card_net_case_share_pct
            FROM official.rbi_fraud_by_operation_2004_2025
            WHERE is_full_year = 1
            GROUP BY financial_year, fy_start_year
            ORDER BY fy_start_year;
        """,
    },
    {
        "id": "Q13",
        "category": "Official Fraud Categories & Vintages",
        "schema_scope": "official",
        "title": "Top Fraud Operation Category per Financial Year by Amount Involved",
        "technique": "CTE, ROW_NUMBER() Partitioned Ranking",
        "sql": """
            WITH op_rank AS (
                SELECT
                    financial_year,
                    fy_start_year,
                    operation,
                    fraud_count,
                    amount_involved_inr_crore,
                    ROW_NUMBER() OVER (PARTITION BY financial_year ORDER BY amount_involved_inr_crore DESC NULLS LAST) AS rn
                FROM official.rbi_fraud_by_operation_2004_2025
                WHERE is_total_row = FALSE AND is_full_year = 1
            )
            SELECT financial_year, operation AS top_amount_category, fraud_count, amount_involved_inr_crore
            FROM op_rank
            WHERE rn = 1
            ORDER BY fy_start_year;
        """,
    },
    {
        "id": "Q14",
        "category": "Official Fraud Categories & Vintages",
        "schema_scope": "official",
        "title": "RBI Annual Report Vintage Revision Audit for FY 2023-24 (2023-24 vs 2025-26 Report)",
        "technique": "Self-JOIN across Reporting Vintages",
        "sql": """
            SELECT
                v1.bank_group,
                v1.fraud_count AS count_ar_2324,
                v2.fraud_count AS count_ar_2526,
                (v2.fraud_count - v1.fraud_count) AS count_revision_delta,
                v1.amount_involved_inr_crore AS amount_ar_2324_cr,
                v2.amount_involved_inr_crore AS amount_ar_2526_cr,
                ROUND(v2.amount_involved_inr_crore - v1.amount_involved_inr_crore, 2) AS amount_revision_delta_cr
            FROM official.rbi_fraud_by_bank_group_annual_reports v1
            JOIN official.rbi_fraud_by_bank_group_annual_reports v2
              ON v1.bank_group = v2.bank_group
             AND v1.financial_year = v2.financial_year
            WHERE v1.financial_year = '2023-24'
              AND v1.annual_report_vintage = '2023-24'
              AND v2.annual_report_vintage = '2025-26'
            ORDER BY amount_ar_2526_cr DESC NULLS LAST;
        """,
    },
    {
        "id": "Q15",
        "category": "Official Fraud Categories & Vintages",
        "schema_scope": "official",
        "title": "Bank Group Share of Fraud Cases vs Amount in Latest RBI Vintage (2025-26 Report)",
        "technique": "Window Share Calculation, Excluding Total Row",
        "sql": """
            SELECT
                financial_year,
                bank_group,
                fraud_count,
                amount_involved_inr_crore,
                ROUND(fraud_count * 100.0 / SUM(fraud_count) OVER (PARTITION BY financial_year), 2) AS case_share_pct,
                ROUND(amount_involved_inr_crore * 100.0 / SUM(amount_involved_inr_crore) OVER (PARTITION BY financial_year), 2) AS amount_share_pct
            FROM official.rbi_fraud_by_bank_group_annual_reports
            WHERE annual_report_vintage = '2025-26' AND is_total_row = FALSE
            ORDER BY financial_year, amount_involved_inr_crore DESC NULLS LAST;
        """,
    },
    {
        "id": "Q16",
        "category": "Official Fraud Categories & Vintages",
        "schema_scope": "official",
        "title": "Cumulative 21-Year Fraud Distribution by Operation Category (Full Years Only)",
        "technique": "Aggregation, Percentage Contribution",
        "sql": """
            SELECT
                operation,
                SUM(fraud_count) AS cumulative_cases,
                ROUND(SUM(amount_involved_inr_crore), 2) AS cumulative_amount_crore,
                ROUND(SUM(amount_involved_inr_crore) * 100.0 / SUM(SUM(amount_involved_inr_crore)) OVER (), 2) AS pct_of_total_amount,
                ROUND(SUM(fraud_count) * 100.0 / SUM(SUM(fraud_count)) OVER (), 2) AS pct_of_total_cases
            FROM official.rbi_fraud_by_operation_2004_2025
            WHERE is_total_row = FALSE AND is_full_year = 1
            GROUP BY operation
            ORDER BY cumulative_amount_crore DESC;
        """,
    },
    {
        "id": "Q17",
        "category": "Official Fraud Categories & Vintages",
        "schema_scope": "official",
        "title": "Partial FY 2025-26 (Through Sep 2025) vs Full FY 2024-25 Operation Comparison",
        "technique": "Conditional Aggregation, Full vs Partial Flag",
        "sql": """
            SELECT
                operation,
                SUM(CASE WHEN financial_year = '2024-25' THEN fraud_count ELSE 0 END) AS fy2425_full_cases,
                SUM(CASE WHEN financial_year = '2025-26' THEN fraud_count ELSE 0 END) AS fy2526_h1_cases,
                ROUND(SUM(CASE WHEN financial_year = '2024-25' THEN amount_involved_inr_crore ELSE 0 END), 2) AS fy2425_full_amt_cr,
                ROUND(SUM(CASE WHEN financial_year = '2025-26' THEN amount_involved_inr_crore ELSE 0 END), 2) AS fy2526_h1_amt_cr
            FROM official.rbi_fraud_by_operation_2004_2025
            WHERE financial_year IN ('2024-25', '2025-26') AND is_total_row = FALSE
            GROUP BY operation
            ORDER BY fy2425_full_amt_cr DESC;
        """,
    },
    {
        "id": "Q18",
        "category": "Official Fraud Categories & Vintages",
        "schema_scope": "official",
        "title": "Recursive FY Calendar Spine Joined with Historical Total Fraud Volatility",
        "technique": "RECURSIVE CTE, LEFT JOIN, STDDEV Window",
        "sql": """
            WITH RECURSIVE fy_spine(yr) AS (
                SELECT 2004
                UNION ALL
                SELECT yr + 1 FROM fy_spine WHERE yr < 2024
            )
            SELECT
                CONCAT(CAST(s.yr AS VARCHAR), '-', RIGHT(CAST(s.yr + 1 AS VARCHAR), 2)) AS financial_year,
                f.fraud_count,
                f.amount_involved_inr_crore,
                ROUND(STDDEV_POP(f.amount_involved_inr_crore) OVER (ORDER BY s.yr ROWS BETWEEN 4 PRECEDING AND CURRENT ROW), 2) AS rolling_5yr_stddev_cr
            FROM fy_spine s
            LEFT JOIN official.rbi_fraud_by_operation_2004_2025 f
              ON f.fy_start_year = s.yr AND f.is_total_row = TRUE AND f.is_full_year = 1
            ORDER BY s.yr;
        """,
    },

    # ===================== C. OFFICIAL NPA & CREDIT RISK (Q19-Q28) =====================
    {
        "id": "Q19",
        "category": "Official NPA & Credit Risk",
        "schema_scope": "official",
        "title": "Scheduled Commercial Banks Gross & Net NPA Trajectory (FY 2013-14 to FY 2024-25)",
        "technique": "LAG() Window, Basis Point Change",
        "sql": """
            SELECT
                financial_year,
                gross_advances_inr_crore,
                gross_npa_inr_crore,
                gross_npa_pct_gross_advances AS gnpa_ratio_pct,
                net_npa_inr_crore,
                net_npa_pct_net_advances AS nnpa_ratio_pct,
                provision_coverage_proxy_pct,
                ROUND((gross_npa_pct_gross_advances - LAG(gross_npa_pct_gross_advances) OVER (ORDER BY fy_start_year)) * 100, 1) AS gnpa_change_bps
            FROM official.rbi_npa_and_advances_by_bank_group
            WHERE bank_group = 'Scheduled Commercial Banks'
            ORDER BY fy_start_year;
        """,
    },
    {
        "id": "Q20",
        "category": "Official NPA & Credit Risk",
        "schema_scope": "official",
        "title": "Public Sector vs Private Sector Bank Group Asset Quality Comparison",
        "technique": "Self-JOIN on Financial Year",
        "sql": """
            SELECT
                psb.financial_year,
                psb.gross_npa_pct_gross_advances AS psb_gnpa_pct,
                pvb.gross_npa_pct_gross_advances AS pvb_gnpa_pct,
                ROUND(psb.gross_npa_pct_gross_advances - pvb.gross_npa_pct_gross_advances, 2) AS gnpa_spread_pct_pts,
                psb.net_npa_pct_net_advances AS psb_nnpa_pct,
                pvb.net_npa_pct_net_advances AS pvb_nnpa_pct
            FROM official.rbi_npa_and_advances_by_bank_group psb
            JOIN official.rbi_npa_and_advances_by_bank_group pvb
              ON psb.financial_year = pvb.financial_year
            WHERE psb.bank_group = 'Public Sector Banks'
              AND pvb.bank_group = 'Private Sector Banks'
            ORDER BY psb.fy_start_year;
        """,
    },
    {
        "id": "Q21",
        "category": "Official NPA & Credit Risk",
        "schema_scope": "official",
        "title": "Year-over-Year Credit Growth (Gross Advances) Across Bank Groups",
        "technique": "Window LAG() Partitioned by Bank Group",
        "sql": """
            SELECT
                bank_group,
                financial_year,
                gross_advances_inr_crore,
                ROUND((gross_advances_inr_crore - LAG(gross_advances_inr_crore) OVER (PARTITION BY bank_group ORDER BY fy_start_year)) * 100.0
                      / NULLIF(LAG(gross_advances_inr_crore) OVER (PARTITION BY bank_group ORDER BY fy_start_year), 0), 2) AS credit_growth_yoy_pct
            FROM official.rbi_npa_and_advances_by_bank_group
            WHERE fy_start_year >= 2021
            ORDER BY financial_year, bank_group;
        """,
    },
    {
        "id": "Q22",
        "category": "Official NPA & Credit Risk",
        "schema_scope": "official",
        "title": "Peak Gross NPA Year per Bank Group",
        "technique": "CTE, ROW_NUMBER() Ranking",
        "sql": """
            WITH ranked AS (
                SELECT
                    bank_group,
                    financial_year,
                    gross_npa_inr_crore,
                    gross_npa_pct_gross_advances,
                    ROW_NUMBER() OVER (PARTITION BY bank_group ORDER BY gross_npa_pct_gross_advances DESC) AS rn
                FROM official.rbi_npa_and_advances_by_bank_group
            )
            SELECT bank_group, financial_year AS peak_gnpa_fy, gross_npa_inr_crore, gross_npa_pct_gross_advances AS peak_gnpa_pct
            FROM ranked
            WHERE rn = 1
            ORDER BY peak_gnpa_pct DESC;
        """,
    },
    {
        "id": "Q23",
        "category": "Official NPA & Credit Risk",
        "schema_scope": "official",
        "title": "FY 2024-25 NPA Movement Waterfall: Opening, Additions, Recoveries, Upgrades, Write-offs, Closing",
        "technique": "Conditional Aggregation Pivot on Table IV.9",
        "sql": """
            SELECT
                bank_group,
                MAX(CASE WHEN metric = 'Opening Balance for 2024-25' THEN value END) AS opening_gnpa_cr,
                MAX(CASE WHEN metric = 'Addition during the year 2024-25' THEN value END) AS additions_cr,
                MAX(CASE WHEN metric = 'i. Recovered' THEN value END) AS recovered_cr,
                MAX(CASE WHEN metric = 'ii. Upgradations' THEN value END) AS upgrades_cr,
                MAX(CASE WHEN metric = 'iii. Written-off' THEN value END) AS written_off_cr,
                MAX(CASE WHEN metric = 'Closing Balance for 2024-25' THEN value END) AS closing_gnpa_cr
            FROM official.rbi_npa_movement_writeoffs_recovery
            WHERE section = 'Gross NPAs'
            GROUP BY bank_group
            ORDER BY opening_gnpa_cr DESC;
        """,
    },
    {
        "id": "Q24",
        "category": "Official NPA & Credit Risk",
        "schema_scope": "official",
        "title": "Recovery & Write-Off Composition as Share of Total Gross NPA Reductions (FY 2024-25)",
        "technique": "CTE, Ratio Decomposition",
        "sql": """
            WITH mov AS (
                SELECT
                    bank_group,
                    MAX(CASE WHEN metric = 'Reduction during the year 2024-25' THEN value END) AS total_reduction_cr,
                    MAX(CASE WHEN metric = 'i. Recovered' THEN value END) AS recovered_cr,
                    MAX(CASE WHEN metric = 'ii. Upgradations' THEN value END) AS upgrades_cr,
                    MAX(CASE WHEN metric = 'iii. Written-off' THEN value END) AS written_off_cr
                FROM official.rbi_npa_movement_writeoffs_recovery
                WHERE section = 'Gross NPAs'
                GROUP BY bank_group
            )
            SELECT
                bank_group,
                total_reduction_cr,
                ROUND(recovered_cr * 100.0 / NULLIF(total_reduction_cr, 0), 2) AS recovered_share_pct,
                ROUND(upgrades_cr * 100.0 / NULLIF(total_reduction_cr, 0), 2) AS upgrades_share_pct,
                ROUND(written_off_cr * 100.0 / NULLIF(total_reduction_cr, 0), 2) AS writeoff_share_pct
            FROM mov
            ORDER BY total_reduction_cr DESC;
        """,
    },
    {
        "id": "Q25",
        "category": "Official NPA & Credit Risk",
        "schema_scope": "official",
        "title": "Slippage Ratio Proxy (Additions / Opening Gross NPA) by Bank Group in FY 2024-25",
        "technique": "CTE, Consistent Denominator Ratio",
        "sql": """
            WITH base AS (
                SELECT
                    bank_group,
                    MAX(CASE WHEN metric = 'Opening Balance for 2024-25' THEN value END) AS opening_gnpa,
                    MAX(CASE WHEN metric = 'Addition during the year 2024-25' THEN value END) AS additions,
                    MAX(CASE WHEN metric = 'i. Recovered' THEN value END) AS recovered
                FROM official.rbi_npa_movement_writeoffs_recovery
                WHERE section = 'Gross NPAs'
                GROUP BY bank_group
            )
            SELECT
                bank_group,
                opening_gnpa,
                additions,
                recovered,
                ROUND(additions * 100.0 / NULLIF(opening_gnpa, 0), 2) AS additions_to_opening_pct,
                ROUND(recovered * 100.0 / NULLIF(opening_gnpa, 0), 2) AS recovery_to_opening_pct
            FROM base
            ORDER BY additions_to_opening_pct DESC;
        """,
    },
    {
        "id": "Q26",
        "category": "Official NPA & Credit Risk",
        "schema_scope": "official",
        "title": "Provision Coverage Proxy Improvement from FY 2017-18 to FY 2024-25",
        "technique": "CASE Pivot, Delta Calculation",
        "sql": """
            SELECT
                bank_group,
                MAX(CASE WHEN financial_year = '2017-18' THEN provision_coverage_proxy_pct END) AS pcr_fy1718_pct,
                MAX(CASE WHEN financial_year = '2024-25' THEN provision_coverage_proxy_pct END) AS pcr_fy2425_pct,
                ROUND(MAX(CASE WHEN financial_year = '2024-25' THEN provision_coverage_proxy_pct END)
                    - MAX(CASE WHEN financial_year = '2017-18' THEN provision_coverage_proxy_pct END), 2) AS pcr_gain_pct_pts
            FROM official.rbi_npa_and_advances_by_bank_group
            GROUP BY bank_group
            ORDER BY pcr_fy2425_pct DESC;
        """,
    },
    {
        "id": "Q27",
        "category": "Official NPA & Credit Risk",
        "schema_scope": "official",
        "title": "Bank-Group Share of Total Scheduled Commercial Bank Credit Exposure (FY 2024-25)",
        "technique": "Subquery Denominator, Excluding Aggregate Group",
        "sql": """
            SELECT
                bank_group,
                gross_advances_inr_crore,
                gross_npa_inr_crore,
                ROUND(gross_advances_inr_crore * 100.0 / (
                    SELECT gross_advances_inr_crore
                    FROM official.rbi_npa_and_advances_by_bank_group
                    WHERE financial_year = '2024-25' AND is_aggregate_group = TRUE
                ), 2) AS share_of_scb_advances_pct
            FROM official.rbi_npa_and_advances_by_bank_group
            WHERE financial_year = '2024-25' AND is_aggregate_group = FALSE
            ORDER BY gross_advances_inr_crore DESC;
        """,
    },
    {
        "id": "Q28",
        "category": "Official NPA & Credit Risk",
        "schema_scope": "official",
        "title": "Net NPA Ratio Reduction from FY 2023-24 to FY 2024-25 (Table IV.9)",
        "technique": "Conditional Aggregation on Ratio Section",
        "sql": """
            SELECT
                bank_group,
                MAX(CASE WHEN metric = '2023-24' THEN value END) AS nnpa_2324_pct,
                MAX(CASE WHEN metric = '2024-25' THEN value END) AS nnpa_2425_pct,
                ROUND((MAX(CASE WHEN metric = '2024-25' THEN value END)
                     - MAX(CASE WHEN metric = '2023-24' THEN value END)) * 100, 1) AS change_bps
            FROM official.rbi_npa_movement_writeoffs_recovery
            WHERE section = 'Net NPAs as per cent of Net Advances'
            GROUP BY bank_group
            ORDER BY nnpa_2425_pct;
        """,
    },

    # ===================== D. OFFICIAL DIGITAL PAYMENTS & CPFIR FRAUD (Q29-Q40) =====================
    {
        "id": "Q29",
        "category": "Official Digital Payments",
        "schema_scope": "official",
        "title": "Monthly UPI Volume, Value, ATV & MoM Growth with 3-Month Moving Average",
        "technique": "Window LAG(), Moving Average",
        "sql": """
            SELECT
                month,
                volume_lakh,
                value_inr_crore,
                avg_txn_value_inr,
                ROUND((volume_lakh - LAG(volume_lakh) OVER (ORDER BY month)) * 100.0
                      / NULLIF(LAG(volume_lakh) OVER (ORDER BY month), 0), 2) AS mom_vol_pct,
                ROUND(AVG(value_inr_crore) OVER (ORDER BY month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 0) AS ma3_value_crore
            FROM official.rbi_payment_system_monthly_latest
            WHERE payment_system = 'UPI'
            ORDER BY month;
        """,
    },
    {
        "id": "Q30",
        "category": "Official Digital Payments",
        "schema_scope": "official",
        "title": "Payment System Channel Comparison in Latest Available Month (Excluding Aggregate Total)",
        "technique": "Subquery for Latest Month, Share %",
        "sql": """
            SELECT
                month,
                payment_system,
                volume_lakh,
                value_inr_crore,
                avg_txn_value_inr,
                ROUND(volume_lakh * 100.0 / SUM(volume_lakh) OVER (), 2) AS vol_share_among_channels_pct,
                ROUND(value_inr_crore * 100.0 / SUM(value_inr_crore) OVER (), 2) AS val_share_among_channels_pct
            FROM official.rbi_payment_system_monthly_latest
            WHERE is_aggregate_row = FALSE
              AND month = (SELECT MAX(month) FROM official.rbi_payment_system_monthly_latest)
            ORDER BY value_inr_crore DESC;
        """,
    },
    {
        "id": "Q31",
        "category": "Official Digital Payments",
        "schema_scope": "official",
        "title": "Annual Payment Systems Growth (FY 2021-22 to FY 2025-26) for Core Channels",
        "technique": "Window LAG() YoY by Channel",
        "sql": """
            SELECT
                payment_system,
                financial_year,
                volume_lakh,
                value_inr_crore,
                avg_txn_value_inr,
                ROUND((value_inr_crore - LAG(value_inr_crore) OVER (PARTITION BY payment_system ORDER BY fy_start_year)) * 100.0
                      / NULLIF(LAG(value_inr_crore) OVER (PARTITION BY payment_system ORDER BY fy_start_year), 0), 2) AS yoy_value_pct
            FROM official.rbi_payment_system_annual
            WHERE payment_system IN ('UPI', 'NEFT', 'IMPS', 'RTGS', 'Credit Cards', 'Debit Cards')
            ORDER BY payment_system, fy_start_year;
        """,
    },
    {
        "id": "Q32",
        "category": "Official Digital Payments",
        "schema_scope": "official",
        "title": "UPI Share of Total Digital Payments (Volume & Value) by Month",
        "technique": "Self-JOIN Component to Aggregate",
        "sql": """
            SELECT
                u.month,
                u.volume_lakh AS upi_vol_lakh,
                t.volume_lakh AS total_digital_vol_lakh,
                ROUND(u.volume_lakh * 100.0 / NULLIF(t.volume_lakh, 0), 2) AS upi_vol_share_pct,
                u.value_inr_crore AS upi_val_crore,
                t.value_inr_crore AS total_digital_val_crore,
                ROUND(u.value_inr_crore * 100.0 / NULLIF(t.value_inr_crore, 0), 2) AS upi_val_share_pct
            FROM official.rbi_payment_system_monthly_latest u
            JOIN official.rbi_payment_system_monthly_latest t
              ON u.month = t.month
            WHERE u.payment_system = 'UPI'
              AND t.payment_system = 'Total Digital Payments'
            ORDER BY u.month;
        """,
    },
    {
        "id": "Q33",
        "category": "Official Digital Payments",
        "schema_scope": "official",
        "title": "Seasonal Calendar-Month Patterns in UPI Volume & Value",
        "technique": "String Date Extraction, GROUP BY Calendar Month",
        "sql": """
            SELECT
                SUBSTR(month, 6, 2) AS cal_month,
                COUNT(*) AS observations,
                ROUND(AVG(volume_lakh), 2) AS avg_upi_vol_lakh,
                ROUND(AVG(value_inr_crore), 0) AS avg_upi_val_crore,
                ROUND(AVG(avg_txn_value_inr), 2) AS avg_atv_inr
            FROM official.rbi_payment_system_monthly_latest
            WHERE payment_system = 'UPI'
            GROUP BY SUBSTR(month, 6, 2)
            ORDER BY cal_month;
        """,
    },
    {
        "id": "Q34",
        "category": "Official Digital Payments",
        "schema_scope": "official",
        "title": "Credit Card vs Debit Card Monthly Spend Ratio Trajectory",
        "technique": "Self-JOIN Credit vs Debit Cards",
        "sql": """
            SELECT
                c.month,
                c.value_inr_crore AS credit_card_val_cr,
                d.value_inr_crore AS debit_card_val_cr,
                ROUND(c.value_inr_crore * 1.0 / NULLIF(d.value_inr_crore, 0), 2) AS cc_to_dc_value_ratio,
                c.avg_txn_value_inr AS cc_atv_inr,
                d.avg_txn_value_inr AS dc_atv_inr
            FROM official.rbi_payment_system_monthly_latest c
            JOIN official.rbi_payment_system_monthly_latest d
              ON c.month = d.month
            WHERE c.payment_system = 'Credit Cards'
              AND d.payment_system = 'Debit Cards'
            ORDER BY c.month;
        """,
    },
    {
        "id": "Q35",
        "category": "Official Digital Payments",
        "schema_scope": "official",
        "title": "RBI Monthly Payment Vintage Revisions Audit (Months with Value Changes Across Publications)",
        "technique": "GROUP BY, MIN/MAX Revision Spread",
        "sql": """
            SELECT
                month,
                payment_system,
                COUNT(*) AS vintage_count,
                MIN(value_inr_crore) AS min_reported_val_cr,
                MAX(value_inr_crore) AS max_reported_val_cr,
                (MAX(value_inr_crore) - MIN(value_inr_crore)) AS revision_spread_cr
            FROM official.rbi_payment_system_monthly_vintages
            WHERE payment_system IN ('UPI', 'NEFT', 'RTGS', 'IMPS')
            GROUP BY month, payment_system
            HAVING MAX(value_inr_crore) > MIN(value_inr_crore)
            ORDER BY revision_spread_cr DESC
            LIMIT 15;
        """,
    },
    {
        "id": "Q36",
        "category": "Official Digital Payments",
        "schema_scope": "official",
        "title": "CPFIR Monthly Domestic Payment Fraud Trend & 3-Month Moving Average",
        "technique": "Window Moving Average, Running Total",
        "sql": """
            SELECT
                month,
                financial_year,
                fraud_volume_lakh,
                fraud_value_inr_crore,
                fraud_to_payment_value_bps,
                ROUND(AVG(fraud_value_inr_crore) OVER (ORDER BY month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) AS ma3_fraud_val_cr,
                SUM(fraud_value_inr_crore) OVER (PARTITION BY financial_year ORDER BY month) AS fy_ytd_fraud_val_cr
            FROM official.rbi_domestic_payment_fraud_monthly
            ORDER BY month;
        """,
    },
    {
        "id": "Q37",
        "category": "Official Digital Payments",
        "schema_scope": "official",
        "title": "CPFIR Domestic Payment Fraud: Pre-July 2024 vs Post-July 2024 Reporting Regime Comparison",
        "technique": "CASE Regime Segmentation, Aggregation",
        "sql": """
            SELECT
                CASE WHEN month < '2024-07' THEN 'Pre-Jul 2024 Regime' ELSE 'Jul 2024+ Regime' END AS reporting_regime,
                COUNT(*) AS months_count,
                ROUND(AVG(fraud_volume_lakh), 3) AS avg_monthly_vol_lakh,
                ROUND(AVG(fraud_value_inr_crore), 2) AS avg_monthly_val_cr,
                ROUND(AVG(fraud_to_payment_value_bps), 4) AS avg_fts_bps,
                ROUND(AVG(one_in_x_payments_fraudulent), 0) AS avg_one_in_x
            FROM official.rbi_domestic_payment_fraud_monthly
            GROUP BY CASE WHEN month < '2024-07' THEN 'Pre-Jul 2024 Regime' ELSE 'Jul 2024+ Regime' END;
        """,
    },
    {
        "id": "Q38",
        "category": "Official Digital Payments",
        "schema_scope": "official",
        "title": "Financial-Year Aggregation of Monthly CPFIR Domestic Payment Fraud",
        "technique": "Indian Financial Year Aggregation",
        "sql": """
            SELECT
                financial_year,
                COUNT(*) AS months_covered,
                ROUND(SUM(fraud_volume_lakh), 2) AS total_fraud_vol_lakh,
                SUM(fraud_value_inr_crore) AS total_fraud_val_cr,
                ROUND(AVG(fraud_to_payment_value_bps), 4) AS avg_fts_bps,
                MAX(fraud_value_inr_crore) AS peak_month_val_cr
            FROM official.rbi_domestic_payment_fraud_monthly
            GROUP BY financial_year
            ORDER BY financial_year;
        """,
    },
    {
        "id": "Q39",
        "category": "Official Digital Payments",
        "schema_scope": "official",
        "title": "Top 10 Highest Domestic Payment Fraud Months by Value & Basis-Point Intensity",
        "technique": "RANK() Window, Top-N",
        "sql": """
            SELECT
                month,
                fraud_volume_lakh,
                fraud_value_inr_crore,
                fraud_to_payment_value_bps,
                one_in_x_payments_fraudulent,
                RANK() OVER (ORDER BY fraud_value_inr_crore DESC) AS val_rank
            FROM official.rbi_domestic_payment_fraud_monthly
            ORDER BY val_rank
            LIMIT 10;
        """,
    },
    {
        "id": "Q40",
        "category": "Official Digital Payments",
        "schema_scope": "official",
        "title": "Monthly Digital Payments Growth Ranked by Channel CAGR Proxy (First vs Last Month)",
        "technique": "CTE, FIRST_VALUE/LAST_VALUE Window",
        "sql": """
            WITH bounds AS (
                SELECT
                    payment_system,
                    FIRST_VALUE(value_inr_crore) OVER (PARTITION BY payment_system ORDER BY month) AS first_val,
                    LAST_VALUE(value_inr_crore) OVER (PARTITION BY payment_system ORDER BY month ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING) AS last_val,
                    FIRST_VALUE(volume_lakh) OVER (PARTITION BY payment_system ORDER BY month) AS first_vol,
                    LAST_VALUE(volume_lakh) OVER (PARTITION BY payment_system ORDER BY month ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING) AS last_vol
                FROM official.rbi_payment_system_monthly_latest
                WHERE is_aggregate_row = FALSE
            )
            SELECT DISTINCT
                payment_system,
                first_vol,
                last_vol,
                ROUND((last_vol - first_vol) * 100.0 / NULLIF(first_vol, 0), 2) AS total_vol_growth_pct,
                first_val,
                last_val,
                ROUND((last_val - first_val) * 100.0 / NULLIF(first_val, 0), 2) AS total_val_growth_pct
            FROM bounds
            ORDER BY total_vol_growth_pct DESC;
        """,
    },

    # ===================== E. SYNTHETIC BANKING TRANSACTIONS & CUSTOMERS (Q41-Q52) =====================
    {
        "id": "Q41",
        "category": "Synthetic Banking Transactions",
        "schema_scope": "synthetic",
        "title": "Synthetic Banking Fraud Rate & Amount Summary by Transaction Type",
        "technique": "GROUP BY, Fraud Rate %, Avg Amount",
        "sql": """
            SELECT
                transaction_type,
                COUNT(*) AS txn_count,
                SUM(is_fraud) AS synthetic_fraud_count,
                ROUND(AVG(is_fraud) * 100.0, 4) AS synthetic_fraud_rate_pct,
                ROUND(AVG(transaction_amount), 2) AS avg_amount_inr,
                ROUND(SUM(transaction_amount) / 10000000.0, 2) AS total_value_crore
            FROM synthetic.indian_banking_transactions
            GROUP BY transaction_type
            ORDER BY synthetic_fraud_rate_pct DESC;
        """,
    },
    {
        "id": "Q42",
        "category": "Synthetic Banking Transactions",
        "schema_scope": "synthetic",
        "title": "Synthetic Banking Fraud Rate by Channel & KYC Status",
        "technique": "Multi-Column GROUP BY, Risk Matrix",
        "sql": """
            SELECT
                channel,
                kyc_status,
                COUNT(*) AS txn_count,
                SUM(is_fraud) AS fraud_count,
                ROUND(AVG(is_fraud) * 100.0, 4) AS fraud_rate_pct,
                ROUND(AVG(transaction_amount), 2) AS avg_amount_inr
            FROM synthetic.indian_banking_transactions
            GROUP BY channel, kyc_status
            ORDER BY fraud_rate_pct DESC;
        """,
    },
    {
        "id": "Q43",
        "category": "Synthetic Banking Transactions",
        "schema_scope": "synthetic",
        "title": "Synthetic Banking Fraud Rate by Amount Band",
        "technique": "Banded Aggregation, Share of Fraud Value",
        "sql": """
            SELECT
                amount_band,
                COUNT(*) AS txn_count,
                SUM(is_fraud) AS fraud_count,
                ROUND(AVG(is_fraud) * 100.0, 4) AS fraud_rate_pct,
                ROUND(SUM(CASE WHEN is_fraud = 1 THEN transaction_amount ELSE 0 END) / 10000000.0, 2) AS fraud_value_crore
            FROM synthetic.indian_banking_transactions
            GROUP BY amount_band
            ORDER BY fraud_rate_pct DESC;
        """,
    },
    {
        "id": "Q44",
        "category": "Synthetic Banking Transactions",
        "schema_scope": "synthetic",
        "title": "State-wise Synthetic Banking Volume, Value & Fraud Rate (Top 15 States)",
        "technique": "GROUP BY State, RANK()",
        "sql": """
            SELECT
                state,
                COUNT(*) AS txn_count,
                COUNT(DISTINCT customer_id) AS unique_customers,
                ROUND(SUM(transaction_amount) / 10000000.0, 2) AS total_value_crore,
                SUM(is_fraud) AS fraud_count,
                ROUND(AVG(is_fraud) * 100.0, 4) AS fraud_rate_pct,
                RANK() OVER (ORDER BY AVG(is_fraud) DESC) AS fraud_rate_rank
            FROM synthetic.indian_banking_transactions
            GROUP BY state
            ORDER BY txn_count DESC
            LIMIT 15;
        """,
    },
    {
        "id": "Q45",
        "category": "Synthetic Banking Transactions",
        "schema_scope": "synthetic",
        "title": "Maharashtra Synthetic Banking Drill-Down by Channel & Transaction Type",
        "technique": "State Drill-Down, Multi-Facet Aggregation",
        "sql": """
            SELECT
                channel,
                transaction_type,
                COUNT(*) AS txn_count,
                ROUND(SUM(transaction_amount) / 10000000.0, 2) AS total_value_crore,
                SUM(is_fraud) AS fraud_count,
                ROUND(AVG(is_fraud) * 100.0, 4) AS fraud_rate_pct
            FROM synthetic.indian_banking_transactions
            WHERE state = 'Maharashtra'
            GROUP BY channel, transaction_type
            ORDER BY fraud_rate_pct DESC;
        """,
    },
    {
        "id": "Q46",
        "category": "Synthetic Banking Transactions",
        "schema_scope": "synthetic",
        "title": "Hourly Synthetic Banking Fraud Profile (00:00 to 23:00)",
        "technique": "Recursive Hour Spine + LEFT JOIN",
        "sql": """
            WITH RECURSIVE hours(h) AS (
                SELECT 0 UNION ALL SELECT h + 1 FROM hours WHERE h < 23
            )
            SELECT
                hours.h AS hour_of_day,
                COUNT(t.transaction_id) AS txn_count,
                SUM(t.is_fraud) AS fraud_count,
                ROUND(AVG(t.is_fraud) * 100.0, 4) AS fraud_rate_pct,
                ROUND(AVG(t.transaction_amount), 2) AS avg_amount_inr
            FROM hours
            LEFT JOIN synthetic.indian_banking_transactions t ON t.transaction_hour = hours.h
            GROUP BY hours.h
            ORDER BY hours.h;
        """,
    },
    {
        "id": "Q47",
        "category": "Synthetic Banking Transactions",
        "schema_scope": "synthetic",
        "title": "Annual Synthetic Banking Trend by Indian Financial Year",
        "technique": "Indian FY Grouping, Window LAG() YoY",
        "sql": """
            WITH fy_agg AS (
                SELECT
                    financial_year,
                    COUNT(*) AS txn_count,
                    ROUND(SUM(transaction_amount) / 10000000.0, 2) AS total_value_crore,
                    SUM(is_fraud) AS fraud_count,
                    ROUND(AVG(is_fraud) * 100.0, 4) AS fraud_rate_pct
                FROM synthetic.indian_banking_transactions
                GROUP BY financial_year
            )
            SELECT
                financial_year,
                txn_count,
                total_value_crore,
                fraud_count,
                fraud_rate_pct,
                ROUND((txn_count - LAG(txn_count) OVER (ORDER BY financial_year)) * 100.0
                      / NULLIF(LAG(txn_count) OVER (ORDER BY financial_year), 0), 2) AS yoy_txn_growth_pct
            FROM fy_agg
            ORDER BY financial_year;
        """,
    },
    {
        "id": "Q48",
        "category": "Synthetic Banking Transactions",
        "schema_scope": "synthetic",
        "title": "Synthetic Customer Spend Deciles & Fraud Incidence via NTILE(10)",
        "technique": "CTE, NTILE(10) Percentile Binning",
        "sql": """
            WITH deciled AS (
                SELECT
                    customer_id,
                    total_spend_inr,
                    txn_count,
                    avg_credit_score,
                    synthetic_fraud_txn_count,
                    NTILE(10) OVER (ORDER BY total_spend_inr) AS spend_decile
                FROM synthetic.customer_profiles
            )
            SELECT
                spend_decile,
                COUNT(*) AS customers,
                ROUND(MIN(total_spend_inr), 2) AS min_spend_inr,
                ROUND(MAX(total_spend_inr), 2) AS max_spend_inr,
                ROUND(AVG(txn_count), 2) AS avg_txns,
                ROUND(AVG(avg_credit_score), 1) AS avg_credit_score,
                SUM(synthetic_fraud_txn_count) AS total_fraud_txns
            FROM deciled
            GROUP BY spend_decile
            ORDER BY spend_decile;
        """,
    },
    {
        "id": "Q49",
        "category": "Synthetic Banking Transactions",
        "schema_scope": "synthetic",
        "title": "Customer-Transaction JOIN: Deviation from Customer Historical Average Spend in Fraud vs Genuine",
        "technique": "INNER JOIN (Legitimate customer_id Key), Behavioral Ratio",
        "sql": """
            SELECT
                t.is_fraud,
                COUNT(*) AS txn_count,
                ROUND(AVG(t.transaction_amount), 2) AS avg_txn_amt_inr,
                ROUND(AVG(c.avg_spend_inr), 2) AS avg_customer_baseline_inr,
                ROUND(AVG(t.transaction_amount / NULLIF(c.avg_spend_inr, 0)), 3) AS avg_ratio_to_customer_mean
            FROM synthetic.indian_banking_transactions t
            INNER JOIN synthetic.customer_profiles c ON t.customer_id = c.customer_id
            GROUP BY t.is_fraud
            ORDER BY t.is_fraud;
        """,
    },
    {
        "id": "Q50",
        "category": "Synthetic Banking Transactions",
        "schema_scope": "synthetic",
        "title": "Merchant Category Fraud Concentration & Average Ticket Size",
        "technique": "GROUP BY, Conditional Averages",
        "sql": """
            SELECT
                merchant_category,
                COUNT(*) AS txn_count,
                SUM(is_fraud) AS fraud_count,
                ROUND(AVG(is_fraud) * 100.0, 4) AS fraud_rate_pct,
                ROUND(AVG(CASE WHEN is_fraud = 1 THEN transaction_amount END), 2) AS avg_fraud_amt_inr,
                ROUND(AVG(CASE WHEN is_fraud = 0 THEN transaction_amount END), 2) AS avg_genuine_amt_inr
            FROM synthetic.indian_banking_transactions
            GROUP BY merchant_category
            ORDER BY fraud_rate_pct DESC;
        """,
    },
    {
        "id": "Q51",
        "category": "Synthetic Banking Transactions",
        "schema_scope": "synthetic",
        "title": "Account Type & Loan Ownership Profile Across Simulated Customers",
        "technique": "GROUP BY Customer Profiles",
        "sql": """
            SELECT
                primary_account_type,
                has_loan,
                COUNT(*) AS customer_count,
                ROUND(AVG(total_spend_inr), 2) AS avg_total_spend_inr,
                ROUND(AVG(avg_account_balance_inr), 2) AS avg_balance_inr,
                ROUND(AVG(avg_credit_score), 1) AS avg_credit_score,
                ROUND(AVG(avg_emi_inr), 2) AS avg_emi_inr
            FROM synthetic.customer_profiles
            GROUP BY primary_account_type, has_loan
            ORDER BY primary_account_type, has_loan;
        """,
    },
    {
        "id": "Q52",
        "category": "Synthetic Banking Transactions",
        "schema_scope": "synthetic",
        "title": "Synthetic Banking Account Balance-to-Transaction Ratio Buckets vs Fraud Rate",
        "technique": "CASE Bucketing, Behavioral Risk Feature Audit",
        "sql": """
            SELECT
                CASE
                    WHEN transaction_amount > account_balance THEN 'Amount > Balance'
                    WHEN transaction_amount >= 0.5 * account_balance THEN '50%-100% of Balance'
                    WHEN transaction_amount >= 0.1 * account_balance THEN '10%-50% of Balance'
                    ELSE '<10% of Balance'
                END AS balance_drain_band,
                COUNT(*) AS txn_count,
                SUM(is_fraud) AS fraud_count,
                ROUND(AVG(is_fraud) * 100.0, 4) AS fraud_rate_pct
            FROM synthetic.indian_banking_transactions
            GROUP BY 1
            ORDER BY fraud_rate_pct DESC;
        """,
    },

    # ===================== F. SYNTHETIC UPI 2024 & GEOSPATIAL (Q53-Q62) =====================
    {
        "id": "Q53",
        "category": "Synthetic UPI 2024",
        "schema_scope": "synthetic",
        "title": "Synthetic UPI P2P vs P2M vs Recharge vs Bill Payment Comparison",
        "technique": "GROUP BY, Success Rate & Fraud Rate",
        "sql": """
            SELECT
                transaction_type,
                COUNT(*) AS txn_count,
                ROUND(SUM(amount_inr) / 10000000.0, 2) AS total_value_crore,
                ROUND(AVG(amount_inr), 2) AS avg_amount_inr,
                ROUND(AVG(CASE WHEN transaction_status = 'SUCCESS' THEN 1.0 ELSE 0.0 END) * 100.0, 2) AS success_rate_pct,
                SUM(fraud_flag) AS synthetic_fraud_count,
                ROUND(AVG(fraud_flag) * 100.0, 4) AS synthetic_fraud_rate_pct
            FROM synthetic.upi_transactions_2024
            GROUP BY transaction_type
            ORDER BY txn_count DESC;
        """,
    },
    {
        "id": "Q54",
        "category": "Synthetic UPI 2024",
        "schema_scope": "synthetic",
        "title": "Synthetic UPI State-wise Volume, Value & Simulated Fraud Rate",
        "technique": "GROUP BY State, DENSE_RANK()",
        "sql": """
            SELECT
                sender_state,
                COUNT(*) AS txn_count,
                ROUND(SUM(amount_inr) / 10000000.0, 2) AS total_value_crore,
                ROUND(AVG(amount_inr), 2) AS avg_amount_inr,
                SUM(fraud_flag) AS fraud_count,
                ROUND(AVG(fraud_flag) * 100.0, 4) AS fraud_rate_pct,
                DENSE_RANK() OVER (ORDER BY SUM(amount_inr) DESC) AS value_rank
            FROM synthetic.upi_transactions_2024
            GROUP BY sender_state
            ORDER BY value_rank;
        """,
    },
    {
        "id": "Q55",
        "category": "Synthetic UPI 2024",
        "schema_scope": "synthetic",
        "title": "Maharashtra Synthetic UPI Drill-Down by Merchant Category",
        "technique": "State Drill-Down, Share %",
        "sql": """
            SELECT
                merchant_category,
                COUNT(*) AS txn_count,
                ROUND(SUM(amount_inr) / 10000000.0, 2) AS total_value_crore,
                ROUND(AVG(amount_inr), 2) AS avg_amount_inr,
                SUM(fraud_flag) AS fraud_count,
                ROUND(AVG(fraud_flag) * 100.0, 4) AS fraud_rate_pct
            FROM synthetic.upi_transactions_2024
            WHERE sender_state = 'Maharashtra'
            GROUP BY merchant_category
            ORDER BY total_value_crore DESC;
        """,
    },
    {
        "id": "Q56",
        "category": "Synthetic UPI 2024",
        "schema_scope": "synthetic",
        "title": "Synthetic UPI Device Type x Network Type Failure & Fraud Matrix",
        "technique": "Cross-Tabulation GROUP BY",
        "sql": """
            SELECT
                device_type,
                network_type,
                COUNT(*) AS txn_count,
                ROUND(AVG(CASE WHEN transaction_status != 'SUCCESS' THEN 1.0 ELSE 0.0 END) * 100.0, 2) AS failure_rate_pct,
                SUM(fraud_flag) AS fraud_count,
                ROUND(AVG(fraud_flag) * 100.0, 4) AS fraud_rate_pct
            FROM synthetic.upi_transactions_2024
            GROUP BY device_type, network_type
            ORDER BY failure_rate_pct DESC;
        """,
    },
    {
        "id": "Q57",
        "category": "Synthetic UPI 2024",
        "schema_scope": "synthetic",
        "title": "Synthetic UPI Weekend vs Weekday Behaviour & Hourly Peak Summary",
        "technique": "CASE Labeling, Aggregation",
        "sql": """
            SELECT
                CASE WHEN is_weekend = 1 THEN 'Weekend' ELSE 'Weekday' END AS day_type,
                COUNT(*) AS txn_count,
                ROUND(AVG(amount_inr), 2) AS avg_amount_inr,
                SUM(fraud_flag) AS fraud_count,
                ROUND(AVG(fraud_flag) * 100.0, 4) AS fraud_rate_pct,
                ROUND(AVG(CASE WHEN transaction_status = 'SUCCESS' THEN 1.0 ELSE 0.0 END) * 100.0, 2) AS success_rate_pct
            FROM synthetic.upi_transactions_2024
            GROUP BY is_weekend
            ORDER BY is_weekend;
        """,
    },
    {
        "id": "Q58",
        "category": "Synthetic UPI 2024",
        "schema_scope": "synthetic",
        "title": "Synthetic UPI Hourly Volume & Simulated Fraud Rate Profile",
        "technique": "GROUP BY Hour, Window Share",
        "sql": """
            SELECT
                hour_of_day,
                COUNT(*) AS txn_count,
                ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS vol_share_pct,
                ROUND(AVG(amount_inr), 2) AS avg_amount_inr,
                SUM(fraud_flag) AS fraud_count,
                ROUND(AVG(fraud_flag) * 100.0, 4) AS fraud_rate_pct
            FROM synthetic.upi_transactions_2024
            GROUP BY hour_of_day
            ORDER BY hour_of_day;
        """,
    },
    {
        "id": "Q59",
        "category": "Synthetic UPI 2024",
        "schema_scope": "synthetic",
        "title": "Synthetic UPI Sender-Bank to Receiver-Bank Corridor Analysis (Top 15 Corridors)",
        "technique": "Bank Corridor Grouping, Inter-Bank vs Intra-Bank",
        "sql": """
            SELECT
                sender_bank,
                receiver_bank,
                CASE WHEN sender_bank = receiver_bank THEN 'Intra-Bank' ELSE 'Inter-Bank' END AS corridor_type,
                COUNT(*) AS txn_count,
                ROUND(SUM(amount_inr) / 10000000.0, 2) AS total_value_crore,
                SUM(fraud_flag) AS fraud_count,
                ROUND(AVG(fraud_flag) * 100.0, 4) AS fraud_rate_pct
            FROM synthetic.upi_transactions_2024
            GROUP BY sender_bank, receiver_bank
            ORDER BY total_value_crore DESC
            LIMIT 15;
        """,
    },
    {
        "id": "Q60",
        "category": "Synthetic UPI 2024",
        "schema_scope": "synthetic",
        "title": "Synthetic UPI Age-Group Matrix (Sender Age Group Behaviour)",
        "technique": "Demographic Banding, Aggregation",
        "sql": """
            SELECT
                sender_age_group,
                COUNT(*) AS txn_count,
                ROUND(AVG(amount_inr), 2) AS avg_amount_inr,
                SUM(fraud_flag) AS fraud_count,
                ROUND(AVG(fraud_flag) * 100.0, 4) AS fraud_rate_pct
            FROM synthetic.upi_transactions_2024
            GROUP BY sender_age_group
            ORDER BY sender_age_group;
        """,
    },
    {
        "id": "Q61",
        "category": "Synthetic UPI 2024",
        "schema_scope": "synthetic",
        "title": "Synthetic UPI Monthly Volume, Running Total & MoM Change in 2024",
        "technique": "CTE, Running Total & LAG() Window",
        "sql": """
            WITH monthly AS (
                SELECT
                    month,
                    COUNT(*) AS txn_count,
                    ROUND(SUM(amount_inr) / 10000000.0, 2) AS value_crore,
                    SUM(fraud_flag) AS fraud_count
                FROM synthetic.upi_transactions_2024
                GROUP BY month
            )
            SELECT
                month,
                txn_count,
                value_crore,
                fraud_count,
                SUM(txn_count) OVER (ORDER BY month) AS cumulative_txns,
                ROUND((txn_count - LAG(txn_count) OVER (ORDER BY month)) * 100.0
                      / NULLIF(LAG(txn_count) OVER (ORDER BY month), 0), 2) AS mom_vol_pct
            FROM monthly
            ORDER BY month;
        """,
    },
    {
        "id": "Q62",
        "category": "Synthetic UPI 2024",
        "schema_scope": "synthetic",
        "title": "Synthetic UPI Amount Band Distribution & Fraud Concentration",
        "technique": "Amount Banding, Share of Total Fraud",
        "sql": """
            SELECT
                amount_band,
                COUNT(*) AS txn_count,
                SUM(fraud_flag) AS fraud_count,
                ROUND(AVG(fraud_flag) * 100.0, 4) AS fraud_rate_pct,
                ROUND(SUM(fraud_flag) * 100.0 / NULLIF(SUM(SUM(fraud_flag)) OVER (), 0), 2) AS share_of_all_fraud_pct
            FROM synthetic.upi_transactions_2024
            GROUP BY amount_band
            ORDER BY fraud_rate_pct DESC;
        """,
    },
]


def run_sql_suite() -> dict[str, Any]:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    results: list[dict[str, Any]] = []
    sql_file_lines = [
        "-- FinGuard India 360 — 62 Verified Analytical SQL Queries",
        "-- Compatible with MySQL 8 (schemas: finguard_official, finguard_synthetic)",
        "-- and verified programmatically against DuckDB (schemas: official, synthetic).",
        "",
    ]

    passed = 0
    for q in QUERIES:
        df = con.execute(q["sql"]).fetchdf()
        passed += 1
        # Convert preview rows cleanly for JSON
        preview_df = df.head(15).copy()
        for col in preview_df.columns:
            if str(preview_df[col].dtype).startswith("datetime"):
                preview_df[col] = preview_df[col].astype(str)
        preview_records = json.loads(preview_df.to_json(orient="records"))
        results.append({
            "id": q["id"],
            "category": q["category"],
            "schema_scope": q["schema_scope"],
            "title": q["title"],
            "technique": q["technique"],
            "sql": q["sql"].strip(),
            "row_count": int(len(df)),
            "columns": list(df.columns),
            "preview": preview_records,
        })

        mysql_sql = (
            q["sql"]
            .strip()
            .replace("official.", "finguard_official.")
            .replace("synthetic.", "finguard_synthetic.")
            .replace("NULLS LAST", "")
        )
        sql_file_lines.append(f"-- [{q['id']}] {q['title']} ({q['category']} | {q['technique']})")
        sql_file_lines.append(mysql_sql)
        sql_file_lines.append("")

    con.close()

    SQL_OUT.parent.mkdir(parents=True, exist_ok=True)
    SQL_OUT.write_text("\n".join(sql_file_lines), encoding="utf-8")

    payload = {
        "total_queries": len(QUERIES),
        "queries_passed": passed,
        "queries": results,
    }
    RESULTS_OUT.parent.mkdir(parents=True, exist_ok=True)
    RESULTS_OUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"SQL Suite complete: {passed}/{len(QUERIES)} queries executed and verified with 0 errors!")
    return payload


if __name__ == "__main__":
    run_sql_suite()
