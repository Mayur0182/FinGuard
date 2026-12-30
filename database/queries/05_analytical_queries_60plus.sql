-- FinGuard India 360 — 62 Verified Analytical SQL Queries
-- Compatible with MySQL 8 (schemas: finguard_official, finguard_synthetic)
-- and verified programmatically against DuckDB (schemas: official, synthetic).

-- [Q01] Top 15 Banks by Cumulative Reported Fraud Amount (FY 2022-23 to 2024-25) (Official Bank-wise Fraud | GROUP BY, Aggregation, RANK() Window)
SELECT
                bank_name_as_reported,
                source_annex,
                SUM(fraud_count) AS total_cases,
                ROUND(SUM(amount_involved_inr_crore), 2) AS total_amount_crore,
                RANK() OVER (ORDER BY SUM(amount_involved_inr_crore) DESC) AS amount_rank
            FROM finguard_official.parliament_bankwise_reported_fraud
            WHERE amount_involved_inr_crore IS NOT NULL
            GROUP BY bank_name_as_reported, source_annex
            ORDER BY amount_rank
            LIMIT 15;

-- [Q02] Top 15 Banks by Cumulative Reported Fraud Case Count (Official Bank-wise Fraud | GROUP BY, DENSE_RANK() Window)
SELECT
                bank_name_as_reported,
                source_annex,
                SUM(fraud_count) AS total_cases,
                ROUND(SUM(amount_involved_inr_crore), 2) AS total_amount_crore,
                DENSE_RANK() OVER (ORDER BY SUM(fraud_count) DESC) AS count_rank
            FROM finguard_official.parliament_bankwise_reported_fraud
            WHERE fraud_count IS NOT NULL
            GROUP BY bank_name_as_reported, source_annex
            ORDER BY count_rank
            LIMIT 15;

-- [Q03] Year-over-Year Fraud Amount & Count Growth by Bank using LAG() (Official Bank-wise Fraud | CTE, LAG() Window Function, YoY Growth)
WITH bank_fy AS (
                SELECT
                    bank_name_as_reported,
                    financial_year,
                    fraud_count,
                    amount_involved_inr_crore,
                    LAG(amount_involved_inr_crore) OVER (PARTITION BY bank_name_as_reported ORDER BY financial_year) AS prev_yr_amount,
                    LAG(fraud_count) OVER (PARTITION BY bank_name_as_reported ORDER BY financial_year) AS prev_yr_count
                FROM finguard_official.parliament_bankwise_reported_fraud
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

-- [Q04] Annex-1 (PSBs) vs Annex-2 (Private/Foreign/SFB/Payments) Annual Comparison (Official Bank-wise Fraud | GROUP BY, Conditional Aggregation, Share %)
SELECT
                financial_year,
                source_annex,
                COUNT(DISTINCT bank_name_as_reported) AS banks_count,
                SUM(fraud_count) AS total_cases,
                ROUND(SUM(amount_involved_inr_crore), 2) AS total_amount_crore,
                ROUND(SUM(amount_involved_inr_crore) * 100.0 / SUM(SUM(amount_involved_inr_crore)) OVER (PARTITION BY financial_year), 2) AS share_of_year_amount_pct
            FROM finguard_official.parliament_bankwise_reported_fraud
            GROUP BY financial_year, source_annex
            ORDER BY financial_year, source_annex;

-- [Q05] Fraud Concentration (Top-5 Banks Share of Total Amount per FY) (Official Bank-wise Fraud | CTE, ROW_NUMBER(), Conditional Aggregation)
WITH ranked AS (
                SELECT
                    financial_year,
                    bank_name_as_reported,
                    amount_involved_inr_crore,
                    ROW_NUMBER() OVER (PARTITION BY financial_year ORDER BY amount_involved_inr_crore DESC ) AS rn
                FROM finguard_official.parliament_bankwise_reported_fraud
            )
            SELECT
                financial_year,
                ROUND(SUM(CASE WHEN rn <= 5 THEN amount_involved_inr_crore ELSE 0 END), 2) AS top5_amount_crore,
                ROUND(SUM(amount_involved_inr_crore), 2) AS all_banks_amount_crore,
                ROUND(SUM(CASE WHEN rn <= 5 THEN amount_involved_inr_crore ELSE 0 END) * 100.0 / NULLIF(SUM(amount_involved_inr_crore), 0), 2) AS top5_concentration_pct
            FROM ranked
            GROUP BY financial_year
            ORDER BY financial_year;

-- [Q06] Average Amount Involved per Reported Fraud Case by Bank (Minimum 50 Cases) (Official Bank-wise Fraud | HAVING, Ratio Computation, CASE Banding)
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
            FROM finguard_official.parliament_bankwise_reported_fraud
            GROUP BY bank_name_as_reported, source_annex
            HAVING SUM(fraud_count) >= 50
            ORDER BY avg_crore_per_case DESC
            LIMIT 15;

-- [Q07] Banks Reporting Blank/Dash Values in Parliament Data (Data Completeness Audit) (Official Bank-wise Fraud | NULL Inspection, Conditional Aggregation)
SELECT
                source_annex,
                bank_name_as_reported,
                COUNT(*) AS total_fy_rows,
                SUM(CASE WHEN fraud_count IS NULL THEN 1 ELSE 0 END) AS blank_count_rows,
                SUM(CASE WHEN amount_involved_inr_crore IS NULL THEN 1 ELSE 0 END) AS blank_amount_rows
            FROM finguard_official.parliament_bankwise_reported_fraud
            GROUP BY source_annex, bank_name_as_reported
            HAVING SUM(CASE WHEN fraud_count IS NULL THEN 1 ELSE 0 END) > 0
            ORDER BY blank_count_rows DESC, bank_name_as_reported;

-- [Q08] Pivoted 3-Year Bank Fraud Amount Comparison (FY22-23 vs FY23-24 vs FY24-25) (Official Bank-wise Fraud | Conditional Aggregation Pivot)
SELECT
                bank_name_as_reported,
                source_annex,
                ROUND(SUM(CASE WHEN financial_year = '2022-23' THEN amount_involved_inr_crore ELSE 0 END), 2) AS fy_22_23_cr,
                ROUND(SUM(CASE WHEN financial_year = '2023-24' THEN amount_involved_inr_crore ELSE 0 END), 2) AS fy_23_24_cr,
                ROUND(SUM(CASE WHEN financial_year = '2024-25' THEN amount_involved_inr_crore ELSE 0 END), 2) AS fy_24_25_cr
            FROM finguard_official.parliament_bankwise_reported_fraud
            GROUP BY bank_name_as_reported, source_annex
            ORDER BY fy_24_25_cr DESC
            LIMIT 15;

-- [Q09] Banks Above Annex Mean Reported Fraud Amount in FY 2024-25 (Official Bank-wise Fraud | Correlated Subquery)
SELECT
                p.source_annex,
                p.bank_name_as_reported,
                p.fraud_count,
                p.amount_involved_inr_crore
            FROM finguard_official.parliament_bankwise_reported_fraud p
            WHERE p.financial_year = '2024-25'
              AND p.amount_involved_inr_crore > (
                  SELECT AVG(p2.amount_involved_inr_crore)
                  FROM finguard_official.parliament_bankwise_reported_fraud p2
                  WHERE p2.financial_year = '2024-25'
                    AND p2.source_annex = p.source_annex
              )
            ORDER BY p.amount_involved_inr_crore DESC;

-- [Q10] Cumulative Pareto Share of Reported Fraud Amount in FY 2024-25 (Official Bank-wise Fraud | CTE, Running Total Window Function)
WITH fy25 AS (
                SELECT bank_name_as_reported, amount_involved_inr_crore
                FROM finguard_official.parliament_bankwise_reported_fraud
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

-- [Q11] Historical Annual Fraud Totals & 3-Year Moving Average (FY 2004-05 to FY 2024-25 Full Years) (Official Fraud Categories & Vintages | Window Moving Average, LAG() YoY)
SELECT
                financial_year,
                fraud_count,
                amount_involved_inr_crore,
                ROUND(AVG(amount_involved_inr_crore) OVER (ORDER BY fy_start_year ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) AS ma3_amount_crore,
                ROUND((amount_involved_inr_crore - LAG(amount_involved_inr_crore) OVER (ORDER BY fy_start_year))
                      / NULLIF(LAG(amount_involved_inr_crore) OVER (ORDER BY fy_start_year), 0) * 100, 2) AS yoy_amount_pct
            FROM finguard_official.rbi_fraud_by_operation_2004_2025
            WHERE is_total_row = TRUE AND is_full_year = 1
            ORDER BY fy_start_year;

-- [Q12] Fraud Category Mix Shift: Advances vs Card/Internet Share Across Full Years (Official Fraud Categories & Vintages | CTE, Conditional Aggregation, Ratio Share)
SELECT
                financial_year,
                SUM(CASE WHEN operation = 'Advances' THEN amount_involved_inr_crore ELSE 0 END) AS advances_amt_cr,
                SUM(CASE WHEN operation = 'Card/Internet' THEN amount_involved_inr_crore ELSE 0 END) AS card_net_amt_cr,
                SUM(CASE WHEN operation = 'Advances' THEN fraud_count ELSE 0 END) AS advances_cases,
                SUM(CASE WHEN operation = 'Card/Internet' THEN fraud_count ELSE 0 END) AS card_net_cases,
                ROUND(SUM(CASE WHEN operation = 'Card/Internet' THEN fraud_count ELSE 0 END) * 100.0
                      / NULLIF(SUM(CASE WHEN is_total_row = FALSE THEN fraud_count ELSE 0 END), 0), 2) AS card_net_case_share_pct
            FROM finguard_official.rbi_fraud_by_operation_2004_2025
            WHERE is_full_year = 1
            GROUP BY financial_year, fy_start_year
            ORDER BY fy_start_year;

-- [Q13] Top Fraud Operation Category per Financial Year by Amount Involved (Official Fraud Categories & Vintages | CTE, ROW_NUMBER() Partitioned Ranking)
WITH op_rank AS (
                SELECT
                    financial_year,
                    fy_start_year,
                    operation,
                    fraud_count,
                    amount_involved_inr_crore,
                    ROW_NUMBER() OVER (PARTITION BY financial_year ORDER BY amount_involved_inr_crore DESC ) AS rn
                FROM finguard_official.rbi_fraud_by_operation_2004_2025
                WHERE is_total_row = FALSE AND is_full_year = 1
            )
            SELECT financial_year, operation AS top_amount_category, fraud_count, amount_involved_inr_crore
            FROM op_rank
            WHERE rn = 1
            ORDER BY fy_start_year;

-- [Q14] RBI Annual Report Vintage Revision Audit for FY 2023-24 (2023-24 vs 2025-26 Report) (Official Fraud Categories & Vintages | Self-JOIN across Reporting Vintages)
SELECT
                v1.bank_group,
                v1.fraud_count AS count_ar_2324,
                v2.fraud_count AS count_ar_2526,
                (v2.fraud_count - v1.fraud_count) AS count_revision_delta,
                v1.amount_involved_inr_crore AS amount_ar_2324_cr,
                v2.amount_involved_inr_crore AS amount_ar_2526_cr,
                ROUND(v2.amount_involved_inr_crore - v1.amount_involved_inr_crore, 2) AS amount_revision_delta_cr
            FROM finguard_official.rbi_fraud_by_bank_group_annual_reports v1
            JOIN finguard_official.rbi_fraud_by_bank_group_annual_reports v2
              ON v1.bank_group = v2.bank_group
             AND v1.financial_year = v2.financial_year
            WHERE v1.financial_year = '2023-24'
              AND v1.annual_report_vintage = '2023-24'
              AND v2.annual_report_vintage = '2025-26'
            ORDER BY amount_ar_2526_cr DESC ;

-- [Q15] Bank Group Share of Fraud Cases vs Amount in Latest RBI Vintage (2025-26 Report) (Official Fraud Categories & Vintages | Window Share Calculation, Excluding Total Row)
SELECT
                financial_year,
                bank_group,
                fraud_count,
                amount_involved_inr_crore,
                ROUND(fraud_count * 100.0 / SUM(fraud_count) OVER (PARTITION BY financial_year), 2) AS case_share_pct,
                ROUND(amount_involved_inr_crore * 100.0 / SUM(amount_involved_inr_crore) OVER (PARTITION BY financial_year), 2) AS amount_share_pct
            FROM finguard_official.rbi_fraud_by_bank_group_annual_reports
            WHERE annual_report_vintage = '2025-26' AND is_total_row = FALSE
            ORDER BY financial_year, amount_involved_inr_crore DESC ;

-- [Q16] Cumulative 21-Year Fraud Distribution by Operation Category (Full Years Only) (Official Fraud Categories & Vintages | Aggregation, Percentage Contribution)
SELECT
                operation,
                SUM(fraud_count) AS cumulative_cases,
                ROUND(SUM(amount_involved_inr_crore), 2) AS cumulative_amount_crore,
                ROUND(SUM(amount_involved_inr_crore) * 100.0 / SUM(SUM(amount_involved_inr_crore)) OVER (), 2) AS pct_of_total_amount,
                ROUND(SUM(fraud_count) * 100.0 / SUM(SUM(fraud_count)) OVER (), 2) AS pct_of_total_cases
            FROM finguard_official.rbi_fraud_by_operation_2004_2025
            WHERE is_total_row = FALSE AND is_full_year = 1
            GROUP BY operation
            ORDER BY cumulative_amount_crore DESC;

-- [Q17] Partial FY 2025-26 (Through Sep 2025) vs Full FY 2024-25 Operation Comparison (Official Fraud Categories & Vintages | Conditional Aggregation, Full vs Partial Flag)
SELECT
                operation,
                SUM(CASE WHEN financial_year = '2024-25' THEN fraud_count ELSE 0 END) AS fy2425_full_cases,
                SUM(CASE WHEN financial_year = '2025-26' THEN fraud_count ELSE 0 END) AS fy2526_h1_cases,
                ROUND(SUM(CASE WHEN financial_year = '2024-25' THEN amount_involved_inr_crore ELSE 0 END), 2) AS fy2425_full_amt_cr,
                ROUND(SUM(CASE WHEN financial_year = '2025-26' THEN amount_involved_inr_crore ELSE 0 END), 2) AS fy2526_h1_amt_cr
            FROM finguard_official.rbi_fraud_by_operation_2004_2025
            WHERE financial_year IN ('2024-25', '2025-26') AND is_total_row = FALSE
            GROUP BY operation
            ORDER BY fy2425_full_amt_cr DESC;

-- [Q18] Recursive FY Calendar Spine Joined with Historical Total Fraud Volatility (Official Fraud Categories & Vintages | RECURSIVE CTE, LEFT JOIN, STDDEV Window)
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
            LEFT JOIN finguard_official.rbi_fraud_by_operation_2004_2025 f
              ON f.fy_start_year = s.yr AND f.is_total_row = TRUE AND f.is_full_year = 1
            ORDER BY s.yr;

-- [Q19] Scheduled Commercial Banks Gross & Net NPA Trajectory (FY 2013-14 to FY 2024-25) (Official NPA & Credit Risk | LAG() Window, Basis Point Change)
SELECT
                financial_year,
                gross_advances_inr_crore,
                gross_npa_inr_crore,
                gross_npa_pct_gross_advances AS gnpa_ratio_pct,
                net_npa_inr_crore,
                net_npa_pct_net_advances AS nnpa_ratio_pct,
                provision_coverage_proxy_pct,
                ROUND((gross_npa_pct_gross_advances - LAG(gross_npa_pct_gross_advances) OVER (ORDER BY fy_start_year)) * 100, 1) AS gnpa_change_bps
            FROM finguard_official.rbi_npa_and_advances_by_bank_group
            WHERE bank_group = 'Scheduled Commercial Banks'
            ORDER BY fy_start_year;

-- [Q20] Public Sector vs Private Sector Bank Group Asset Quality Comparison (Official NPA & Credit Risk | Self-JOIN on Financial Year)
SELECT
                psb.financial_year,
                psb.gross_npa_pct_gross_advances AS psb_gnpa_pct,
                pvb.gross_npa_pct_gross_advances AS pvb_gnpa_pct,
                ROUND(psb.gross_npa_pct_gross_advances - pvb.gross_npa_pct_gross_advances, 2) AS gnpa_spread_pct_pts,
                psb.net_npa_pct_net_advances AS psb_nnpa_pct,
                pvb.net_npa_pct_net_advances AS pvb_nnpa_pct
            FROM finguard_official.rbi_npa_and_advances_by_bank_group psb
            JOIN finguard_official.rbi_npa_and_advances_by_bank_group pvb
              ON psb.financial_year = pvb.financial_year
            WHERE psb.bank_group = 'Public Sector Banks'
              AND pvb.bank_group = 'Private Sector Banks'
            ORDER BY psb.fy_start_year;

-- [Q21] Year-over-Year Credit Growth (Gross Advances) Across Bank Groups (Official NPA & Credit Risk | Window LAG() Partitioned by Bank Group)
SELECT
                bank_group,
                financial_year,
                gross_advances_inr_crore,
                ROUND((gross_advances_inr_crore - LAG(gross_advances_inr_crore) OVER (PARTITION BY bank_group ORDER BY fy_start_year)) * 100.0
                      / NULLIF(LAG(gross_advances_inr_crore) OVER (PARTITION BY bank_group ORDER BY fy_start_year), 0), 2) AS credit_growth_yoy_pct
            FROM finguard_official.rbi_npa_and_advances_by_bank_group
            WHERE fy_start_year >= 2021
            ORDER BY financial_year, bank_group;

-- [Q22] Peak Gross NPA Year per Bank Group (Official NPA & Credit Risk | CTE, ROW_NUMBER() Ranking)
WITH ranked AS (
                SELECT
                    bank_group,
                    financial_year,
                    gross_npa_inr_crore,
                    gross_npa_pct_gross_advances,
                    ROW_NUMBER() OVER (PARTITION BY bank_group ORDER BY gross_npa_pct_gross_advances DESC) AS rn
                FROM finguard_official.rbi_npa_and_advances_by_bank_group
            )
            SELECT bank_group, financial_year AS peak_gnpa_fy, gross_npa_inr_crore, gross_npa_pct_gross_advances AS peak_gnpa_pct
            FROM ranked
            WHERE rn = 1
            ORDER BY peak_gnpa_pct DESC;

-- [Q23] FY 2024-25 NPA Movement Waterfall: Opening, Additions, Recoveries, Upgrades, Write-offs, Closing (Official NPA & Credit Risk | Conditional Aggregation Pivot on Table IV.9)
SELECT
                bank_group,
                MAX(CASE WHEN metric = 'Opening Balance for 2024-25' THEN value END) AS opening_gnpa_cr,
                MAX(CASE WHEN metric = 'Addition during the year 2024-25' THEN value END) AS additions_cr,
                MAX(CASE WHEN metric = 'i. Recovered' THEN value END) AS recovered_cr,
                MAX(CASE WHEN metric = 'ii. Upgradations' THEN value END) AS upgrades_cr,
                MAX(CASE WHEN metric = 'iii. Written-off' THEN value END) AS written_off_cr,
                MAX(CASE WHEN metric = 'Closing Balance for 2024-25' THEN value END) AS closing_gnpa_cr
            FROM finguard_official.rbi_npa_movement_writeoffs_recovery
            WHERE section = 'Gross NPAs'
            GROUP BY bank_group
            ORDER BY opening_gnpa_cr DESC;

-- [Q24] Recovery & Write-Off Composition as Share of Total Gross NPA Reductions (FY 2024-25) (Official NPA & Credit Risk | CTE, Ratio Decomposition)
WITH mov AS (
                SELECT
                    bank_group,
                    MAX(CASE WHEN metric = 'Reduction during the year 2024-25' THEN value END) AS total_reduction_cr,
                    MAX(CASE WHEN metric = 'i. Recovered' THEN value END) AS recovered_cr,
                    MAX(CASE WHEN metric = 'ii. Upgradations' THEN value END) AS upgrades_cr,
                    MAX(CASE WHEN metric = 'iii. Written-off' THEN value END) AS written_off_cr
                FROM finguard_official.rbi_npa_movement_writeoffs_recovery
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

-- [Q25] Slippage Ratio Proxy (Additions / Opening Gross NPA) by Bank Group in FY 2024-25 (Official NPA & Credit Risk | CTE, Consistent Denominator Ratio)
WITH base AS (
                SELECT
                    bank_group,
                    MAX(CASE WHEN metric = 'Opening Balance for 2024-25' THEN value END) AS opening_gnpa,
                    MAX(CASE WHEN metric = 'Addition during the year 2024-25' THEN value END) AS additions,
                    MAX(CASE WHEN metric = 'i. Recovered' THEN value END) AS recovered
                FROM finguard_official.rbi_npa_movement_writeoffs_recovery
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

-- [Q26] Provision Coverage Proxy Improvement from FY 2017-18 to FY 2024-25 (Official NPA & Credit Risk | CASE Pivot, Delta Calculation)
SELECT
                bank_group,
                MAX(CASE WHEN financial_year = '2017-18' THEN provision_coverage_proxy_pct END) AS pcr_fy1718_pct,
                MAX(CASE WHEN financial_year = '2024-25' THEN provision_coverage_proxy_pct END) AS pcr_fy2425_pct,
                ROUND(MAX(CASE WHEN financial_year = '2024-25' THEN provision_coverage_proxy_pct END)
                    - MAX(CASE WHEN financial_year = '2017-18' THEN provision_coverage_proxy_pct END), 2) AS pcr_gain_pct_pts
            FROM finguard_official.rbi_npa_and_advances_by_bank_group
            GROUP BY bank_group
            ORDER BY pcr_fy2425_pct DESC;

-- [Q27] Bank-Group Share of Total Scheduled Commercial Bank Credit Exposure (FY 2024-25) (Official NPA & Credit Risk | Subquery Denominator, Excluding Aggregate Group)
SELECT
                bank_group,
                gross_advances_inr_crore,
                gross_npa_inr_crore,
                ROUND(gross_advances_inr_crore * 100.0 / (
                    SELECT gross_advances_inr_crore
                    FROM finguard_official.rbi_npa_and_advances_by_bank_group
                    WHERE financial_year = '2024-25' AND is_aggregate_group = TRUE
                ), 2) AS share_of_scb_advances_pct
            FROM finguard_official.rbi_npa_and_advances_by_bank_group
            WHERE financial_year = '2024-25' AND is_aggregate_group = FALSE
            ORDER BY gross_advances_inr_crore DESC;

-- [Q28] Net NPA Ratio Reduction from FY 2023-24 to FY 2024-25 (Table IV.9) (Official NPA & Credit Risk | Conditional Aggregation on Ratio Section)
SELECT
                bank_group,
                MAX(CASE WHEN metric = '2023-24' THEN value END) AS nnpa_2324_pct,
                MAX(CASE WHEN metric = '2024-25' THEN value END) AS nnpa_2425_pct,
                ROUND((MAX(CASE WHEN metric = '2024-25' THEN value END)
                     - MAX(CASE WHEN metric = '2023-24' THEN value END)) * 100, 1) AS change_bps
            FROM finguard_official.rbi_npa_movement_writeoffs_recovery
            WHERE section = 'Net NPAs as per cent of Net Advances'
            GROUP BY bank_group
            ORDER BY nnpa_2425_pct;

-- [Q29] Monthly UPI Volume, Value, ATV & MoM Growth with 3-Month Moving Average (Official Digital Payments | Window LAG(), Moving Average)
SELECT
                month,
                volume_lakh,
                value_inr_crore,
                avg_txn_value_inr,
                ROUND((volume_lakh - LAG(volume_lakh) OVER (ORDER BY month)) * 100.0
                      / NULLIF(LAG(volume_lakh) OVER (ORDER BY month), 0), 2) AS mom_vol_pct,
                ROUND(AVG(value_inr_crore) OVER (ORDER BY month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 0) AS ma3_value_crore
            FROM finguard_official.rbi_payment_system_monthly_latest
            WHERE payment_system = 'UPI'
            ORDER BY month;

-- [Q30] Payment System Channel Comparison in Latest Available Month (Excluding Aggregate Total) (Official Digital Payments | Subquery for Latest Month, Share %)
SELECT
                month,
                payment_system,
                volume_lakh,
                value_inr_crore,
                avg_txn_value_inr,
                ROUND(volume_lakh * 100.0 / SUM(volume_lakh) OVER (), 2) AS vol_share_among_channels_pct,
                ROUND(value_inr_crore * 100.0 / SUM(value_inr_crore) OVER (), 2) AS val_share_among_channels_pct
            FROM finguard_official.rbi_payment_system_monthly_latest
            WHERE is_aggregate_row = FALSE
              AND month = (SELECT MAX(month) FROM finguard_official.rbi_payment_system_monthly_latest)
            ORDER BY value_inr_crore DESC;

-- [Q31] Annual Payment Systems Growth (FY 2021-22 to FY 2025-26) for Core Channels (Official Digital Payments | Window LAG() YoY by Channel)
SELECT
                payment_system,
                financial_year,
                volume_lakh,
                value_inr_crore,
                avg_txn_value_inr,
                ROUND((value_inr_crore - LAG(value_inr_crore) OVER (PARTITION BY payment_system ORDER BY fy_start_year)) * 100.0
                      / NULLIF(LAG(value_inr_crore) OVER (PARTITION BY payment_system ORDER BY fy_start_year), 0), 2) AS yoy_value_pct
            FROM finguard_official.rbi_payment_system_annual
            WHERE payment_system IN ('UPI', 'NEFT', 'IMPS', 'RTGS', 'Credit Cards', 'Debit Cards')
            ORDER BY payment_system, fy_start_year;

-- [Q32] UPI Share of Total Digital Payments (Volume & Value) by Month (Official Digital Payments | Self-JOIN Component to Aggregate)
SELECT
                u.month,
                u.volume_lakh AS upi_vol_lakh,
                t.volume_lakh AS total_digital_vol_lakh,
                ROUND(u.volume_lakh * 100.0 / NULLIF(t.volume_lakh, 0), 2) AS upi_vol_share_pct,
                u.value_inr_crore AS upi_val_crore,
                t.value_inr_crore AS total_digital_val_crore,
                ROUND(u.value_inr_crore * 100.0 / NULLIF(t.value_inr_crore, 0), 2) AS upi_val_share_pct
            FROM finguard_official.rbi_payment_system_monthly_latest u
            JOIN finguard_official.rbi_payment_system_monthly_latest t
              ON u.month = t.month
            WHERE u.payment_system = 'UPI'
              AND t.payment_system = 'Total Digital Payments'
            ORDER BY u.month;

-- [Q33] Seasonal Calendar-Month Patterns in UPI Volume & Value (Official Digital Payments | String Date Extraction, GROUP BY Calendar Month)
SELECT
                SUBSTR(month, 6, 2) AS cal_month,
                COUNT(*) AS observations,
                ROUND(AVG(volume_lakh), 2) AS avg_upi_vol_lakh,
                ROUND(AVG(value_inr_crore), 0) AS avg_upi_val_crore,
                ROUND(AVG(avg_txn_value_inr), 2) AS avg_atv_inr
            FROM finguard_official.rbi_payment_system_monthly_latest
            WHERE payment_system = 'UPI'
            GROUP BY SUBSTR(month, 6, 2)
            ORDER BY cal_month;

-- [Q34] Credit Card vs Debit Card Monthly Spend Ratio Trajectory (Official Digital Payments | Self-JOIN Credit vs Debit Cards)
SELECT
                c.month,
                c.value_inr_crore AS credit_card_val_cr,
                d.value_inr_crore AS debit_card_val_cr,
                ROUND(c.value_inr_crore * 1.0 / NULLIF(d.value_inr_crore, 0), 2) AS cc_to_dc_value_ratio,
                c.avg_txn_value_inr AS cc_atv_inr,
                d.avg_txn_value_inr AS dc_atv_inr
            FROM finguard_official.rbi_payment_system_monthly_latest c
            JOIN finguard_official.rbi_payment_system_monthly_latest d
              ON c.month = d.month
            WHERE c.payment_system = 'Credit Cards'
              AND d.payment_system = 'Debit Cards'
            ORDER BY c.month;

-- [Q35] RBI Monthly Payment Vintage Revisions Audit (Months with Value Changes Across Publications) (Official Digital Payments | GROUP BY, MIN/MAX Revision Spread)
SELECT
                month,
                payment_system,
                COUNT(*) AS vintage_count,
                MIN(value_inr_crore) AS min_reported_val_cr,
                MAX(value_inr_crore) AS max_reported_val_cr,
                (MAX(value_inr_crore) - MIN(value_inr_crore)) AS revision_spread_cr
            FROM finguard_official.rbi_payment_system_monthly_vintages
            WHERE payment_system IN ('UPI', 'NEFT', 'RTGS', 'IMPS')
            GROUP BY month, payment_system
            HAVING MAX(value_inr_crore) > MIN(value_inr_crore)
            ORDER BY revision_spread_cr DESC
            LIMIT 15;

-- [Q36] CPFIR Monthly Domestic Payment Fraud Trend & 3-Month Moving Average (Official Digital Payments | Window Moving Average, Running Total)
SELECT
                month,
                financial_year,
                fraud_volume_lakh,
                fraud_value_inr_crore,
                fraud_to_payment_value_bps,
                ROUND(AVG(fraud_value_inr_crore) OVER (ORDER BY month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) AS ma3_fraud_val_cr,
                SUM(fraud_value_inr_crore) OVER (PARTITION BY financial_year ORDER BY month) AS fy_ytd_fraud_val_cr
            FROM finguard_official.rbi_domestic_payment_fraud_monthly
            ORDER BY month;

-- [Q37] CPFIR Domestic Payment Fraud: Pre-July 2024 vs Post-July 2024 Reporting Regime Comparison (Official Digital Payments | CASE Regime Segmentation, Aggregation)
SELECT
                CASE WHEN month < '2024-07' THEN 'Pre-Jul 2024 Regime' ELSE 'Jul 2024+ Regime' END AS reporting_regime,
                COUNT(*) AS months_count,
                ROUND(AVG(fraud_volume_lakh), 3) AS avg_monthly_vol_lakh,
                ROUND(AVG(fraud_value_inr_crore), 2) AS avg_monthly_val_cr,
                ROUND(AVG(fraud_to_payment_value_bps), 4) AS avg_fts_bps,
                ROUND(AVG(one_in_x_payments_fraudulent), 0) AS avg_one_in_x
            FROM finguard_official.rbi_domestic_payment_fraud_monthly
            GROUP BY CASE WHEN month < '2024-07' THEN 'Pre-Jul 2024 Regime' ELSE 'Jul 2024+ Regime' END;

-- [Q38] Financial-Year Aggregation of Monthly CPFIR Domestic Payment Fraud (Official Digital Payments | Indian Financial Year Aggregation)
SELECT
                financial_year,
                COUNT(*) AS months_covered,
                ROUND(SUM(fraud_volume_lakh), 2) AS total_fraud_vol_lakh,
                SUM(fraud_value_inr_crore) AS total_fraud_val_cr,
                ROUND(AVG(fraud_to_payment_value_bps), 4) AS avg_fts_bps,
                MAX(fraud_value_inr_crore) AS peak_month_val_cr
            FROM finguard_official.rbi_domestic_payment_fraud_monthly
            GROUP BY financial_year
            ORDER BY financial_year;

-- [Q39] Top 10 Highest Domestic Payment Fraud Months by Value & Basis-Point Intensity (Official Digital Payments | RANK() Window, Top-N)
SELECT
                month,
                fraud_volume_lakh,
                fraud_value_inr_crore,
                fraud_to_payment_value_bps,
                one_in_x_payments_fraudulent,
                RANK() OVER (ORDER BY fraud_value_inr_crore DESC) AS val_rank
            FROM finguard_official.rbi_domestic_payment_fraud_monthly
            ORDER BY val_rank
            LIMIT 10;

-- [Q40] Monthly Digital Payments Growth Ranked by Channel CAGR Proxy (First vs Last Month) (Official Digital Payments | CTE, FIRST_VALUE/LAST_VALUE Window)
WITH bounds AS (
                SELECT
                    payment_system,
                    FIRST_VALUE(value_inr_crore) OVER (PARTITION BY payment_system ORDER BY month) AS first_val,
                    LAST_VALUE(value_inr_crore) OVER (PARTITION BY payment_system ORDER BY month ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING) AS last_val,
                    FIRST_VALUE(volume_lakh) OVER (PARTITION BY payment_system ORDER BY month) AS first_vol,
                    LAST_VALUE(volume_lakh) OVER (PARTITION BY payment_system ORDER BY month ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING) AS last_vol
                FROM finguard_official.rbi_payment_system_monthly_latest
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

-- [Q41] Synthetic Banking Fraud Rate & Amount Summary by Transaction Type (Synthetic Banking Transactions | GROUP BY, Fraud Rate %, Avg Amount)
SELECT
                transaction_type,
                COUNT(*) AS txn_count,
                SUM(is_fraud) AS synthetic_fraud_count,
                ROUND(AVG(is_fraud) * 100.0, 4) AS synthetic_fraud_rate_pct,
                ROUND(AVG(transaction_amount), 2) AS avg_amount_inr,
                ROUND(SUM(transaction_amount) / 10000000.0, 2) AS total_value_crore
            FROM finguard_synthetic.indian_banking_transactions
            GROUP BY transaction_type
            ORDER BY synthetic_fraud_rate_pct DESC;

-- [Q42] Synthetic Banking Fraud Rate by Channel & KYC Status (Synthetic Banking Transactions | Multi-Column GROUP BY, Risk Matrix)
SELECT
                channel,
                kyc_status,
                COUNT(*) AS txn_count,
                SUM(is_fraud) AS fraud_count,
                ROUND(AVG(is_fraud) * 100.0, 4) AS fraud_rate_pct,
                ROUND(AVG(transaction_amount), 2) AS avg_amount_inr
            FROM finguard_synthetic.indian_banking_transactions
            GROUP BY channel, kyc_status
            ORDER BY fraud_rate_pct DESC;

-- [Q43] Synthetic Banking Fraud Rate by Amount Band (Synthetic Banking Transactions | Banded Aggregation, Share of Fraud Value)
SELECT
                amount_band,
                COUNT(*) AS txn_count,
                SUM(is_fraud) AS fraud_count,
                ROUND(AVG(is_fraud) * 100.0, 4) AS fraud_rate_pct,
                ROUND(SUM(CASE WHEN is_fraud = 1 THEN transaction_amount ELSE 0 END) / 10000000.0, 2) AS fraud_value_crore
            FROM finguard_synthetic.indian_banking_transactions
            GROUP BY amount_band
            ORDER BY fraud_rate_pct DESC;

-- [Q44] State-wise Synthetic Banking Volume, Value & Fraud Rate (Top 15 States) (Synthetic Banking Transactions | GROUP BY State, RANK())
SELECT
                state,
                COUNT(*) AS txn_count,
                COUNT(DISTINCT customer_id) AS unique_customers,
                ROUND(SUM(transaction_amount) / 10000000.0, 2) AS total_value_crore,
                SUM(is_fraud) AS fraud_count,
                ROUND(AVG(is_fraud) * 100.0, 4) AS fraud_rate_pct,
                RANK() OVER (ORDER BY AVG(is_fraud) DESC) AS fraud_rate_rank
            FROM finguard_synthetic.indian_banking_transactions
            GROUP BY state
            ORDER BY txn_count DESC
            LIMIT 15;

-- [Q45] Maharashtra Synthetic Banking Drill-Down by Channel & Transaction Type (Synthetic Banking Transactions | State Drill-Down, Multi-Facet Aggregation)
SELECT
                channel,
                transaction_type,
                COUNT(*) AS txn_count,
                ROUND(SUM(transaction_amount) / 10000000.0, 2) AS total_value_crore,
                SUM(is_fraud) AS fraud_count,
                ROUND(AVG(is_fraud) * 100.0, 4) AS fraud_rate_pct
            FROM finguard_synthetic.indian_banking_transactions
            WHERE state = 'Maharashtra'
            GROUP BY channel, transaction_type
            ORDER BY fraud_rate_pct DESC;

-- [Q46] Hourly Synthetic Banking Fraud Profile (00:00 to 23:00) (Synthetic Banking Transactions | Recursive Hour Spine + LEFT JOIN)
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
            LEFT JOIN finguard_synthetic.indian_banking_transactions t ON t.transaction_hour = hours.h
            GROUP BY hours.h
            ORDER BY hours.h;

-- [Q47] Annual Synthetic Banking Trend by Indian Financial Year (Synthetic Banking Transactions | Indian FY Grouping, Window LAG() YoY)
WITH fy_agg AS (
                SELECT
                    financial_year,
                    COUNT(*) AS txn_count,
                    ROUND(SUM(transaction_amount) / 10000000.0, 2) AS total_value_crore,
                    SUM(is_fraud) AS fraud_count,
                    ROUND(AVG(is_fraud) * 100.0, 4) AS fraud_rate_pct
                FROM finguard_synthetic.indian_banking_transactions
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

-- [Q48] Synthetic Customer Spend Deciles & Fraud Incidence via NTILE(10) (Synthetic Banking Transactions | CTE, NTILE(10) Percentile Binning)
WITH deciled AS (
                SELECT
                    customer_id,
                    total_spend_inr,
                    txn_count,
                    avg_credit_score,
                    synthetic_fraud_txn_count,
                    NTILE(10) OVER (ORDER BY total_spend_inr) AS spend_decile
                FROM finguard_synthetic.customer_profiles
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

-- [Q49] Customer-Transaction JOIN: Deviation from Customer Historical Average Spend in Fraud vs Genuine (Synthetic Banking Transactions | INNER JOIN (Legitimate customer_id Key), Behavioral Ratio)
SELECT
                t.is_fraud,
                COUNT(*) AS txn_count,
                ROUND(AVG(t.transaction_amount), 2) AS avg_txn_amt_inr,
                ROUND(AVG(c.avg_spend_inr), 2) AS avg_customer_baseline_inr,
                ROUND(AVG(t.transaction_amount / NULLIF(c.avg_spend_inr, 0)), 3) AS avg_ratio_to_customer_mean
            FROM finguard_synthetic.indian_banking_transactions t
            INNER JOIN finguard_synthetic.customer_profiles c ON t.customer_id = c.customer_id
            GROUP BY t.is_fraud
            ORDER BY t.is_fraud;

-- [Q50] Merchant Category Fraud Concentration & Average Ticket Size (Synthetic Banking Transactions | GROUP BY, Conditional Averages)
SELECT
                merchant_category,
                COUNT(*) AS txn_count,
                SUM(is_fraud) AS fraud_count,
                ROUND(AVG(is_fraud) * 100.0, 4) AS fraud_rate_pct,
                ROUND(AVG(CASE WHEN is_fraud = 1 THEN transaction_amount END), 2) AS avg_fraud_amt_inr,
                ROUND(AVG(CASE WHEN is_fraud = 0 THEN transaction_amount END), 2) AS avg_genuine_amt_inr
            FROM finguard_synthetic.indian_banking_transactions
            GROUP BY merchant_category
            ORDER BY fraud_rate_pct DESC;

-- [Q51] Account Type & Loan Ownership Profile Across Simulated Customers (Synthetic Banking Transactions | GROUP BY Customer Profiles)
SELECT
                primary_account_type,
                has_loan,
                COUNT(*) AS customer_count,
                ROUND(AVG(total_spend_inr), 2) AS avg_total_spend_inr,
                ROUND(AVG(avg_account_balance_inr), 2) AS avg_balance_inr,
                ROUND(AVG(avg_credit_score), 1) AS avg_credit_score,
                ROUND(AVG(avg_emi_inr), 2) AS avg_emi_inr
            FROM finguard_synthetic.customer_profiles
            GROUP BY primary_account_type, has_loan
            ORDER BY primary_account_type, has_loan;

-- [Q52] Synthetic Banking Account Balance-to-Transaction Ratio Buckets vs Fraud Rate (Synthetic Banking Transactions | CASE Bucketing, Behavioral Risk Feature Audit)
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
            FROM finguard_synthetic.indian_banking_transactions
            GROUP BY 1
            ORDER BY fraud_rate_pct DESC;

-- [Q53] Synthetic UPI P2P vs P2M vs Recharge vs Bill Payment Comparison (Synthetic UPI 2024 | GROUP BY, Success Rate & Fraud Rate)
SELECT
                transaction_type,
                COUNT(*) AS txn_count,
                ROUND(SUM(amount_inr) / 10000000.0, 2) AS total_value_crore,
                ROUND(AVG(amount_inr), 2) AS avg_amount_inr,
                ROUND(AVG(CASE WHEN transaction_status = 'SUCCESS' THEN 1.0 ELSE 0.0 END) * 100.0, 2) AS success_rate_pct,
                SUM(fraud_flag) AS synthetic_fraud_count,
                ROUND(AVG(fraud_flag) * 100.0, 4) AS synthetic_fraud_rate_pct
            FROM finguard_synthetic.upi_transactions_2024
            GROUP BY transaction_type
            ORDER BY txn_count DESC;

-- [Q54] Synthetic UPI State-wise Volume, Value & Simulated Fraud Rate (Synthetic UPI 2024 | GROUP BY State, DENSE_RANK())
SELECT
                sender_state,
                COUNT(*) AS txn_count,
                ROUND(SUM(amount_inr) / 10000000.0, 2) AS total_value_crore,
                ROUND(AVG(amount_inr), 2) AS avg_amount_inr,
                SUM(fraud_flag) AS fraud_count,
                ROUND(AVG(fraud_flag) * 100.0, 4) AS fraud_rate_pct,
                DENSE_RANK() OVER (ORDER BY SUM(amount_inr) DESC) AS value_rank
            FROM finguard_synthetic.upi_transactions_2024
            GROUP BY sender_state
            ORDER BY value_rank;

-- [Q55] Maharashtra Synthetic UPI Drill-Down by Merchant Category (Synthetic UPI 2024 | State Drill-Down, Share %)
SELECT
                merchant_category,
                COUNT(*) AS txn_count,
                ROUND(SUM(amount_inr) / 10000000.0, 2) AS total_value_crore,
                ROUND(AVG(amount_inr), 2) AS avg_amount_inr,
                SUM(fraud_flag) AS fraud_count,
                ROUND(AVG(fraud_flag) * 100.0, 4) AS fraud_rate_pct
            FROM finguard_synthetic.upi_transactions_2024
            WHERE sender_state = 'Maharashtra'
            GROUP BY merchant_category
            ORDER BY total_value_crore DESC;

-- [Q56] Synthetic UPI Device Type x Network Type Failure & Fraud Matrix (Synthetic UPI 2024 | Cross-Tabulation GROUP BY)
SELECT
                device_type,
                network_type,
                COUNT(*) AS txn_count,
                ROUND(AVG(CASE WHEN transaction_status != 'SUCCESS' THEN 1.0 ELSE 0.0 END) * 100.0, 2) AS failure_rate_pct,
                SUM(fraud_flag) AS fraud_count,
                ROUND(AVG(fraud_flag) * 100.0, 4) AS fraud_rate_pct
            FROM finguard_synthetic.upi_transactions_2024
            GROUP BY device_type, network_type
            ORDER BY failure_rate_pct DESC;

-- [Q57] Synthetic UPI Weekend vs Weekday Behaviour & Hourly Peak Summary (Synthetic UPI 2024 | CASE Labeling, Aggregation)
SELECT
                CASE WHEN is_weekend = 1 THEN 'Weekend' ELSE 'Weekday' END AS day_type,
                COUNT(*) AS txn_count,
                ROUND(AVG(amount_inr), 2) AS avg_amount_inr,
                SUM(fraud_flag) AS fraud_count,
                ROUND(AVG(fraud_flag) * 100.0, 4) AS fraud_rate_pct,
                ROUND(AVG(CASE WHEN transaction_status = 'SUCCESS' THEN 1.0 ELSE 0.0 END) * 100.0, 2) AS success_rate_pct
            FROM finguard_synthetic.upi_transactions_2024
            GROUP BY is_weekend
            ORDER BY is_weekend;

-- [Q58] Synthetic UPI Hourly Volume & Simulated Fraud Rate Profile (Synthetic UPI 2024 | GROUP BY Hour, Window Share)
SELECT
                hour_of_day,
                COUNT(*) AS txn_count,
                ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS vol_share_pct,
                ROUND(AVG(amount_inr), 2) AS avg_amount_inr,
                SUM(fraud_flag) AS fraud_count,
                ROUND(AVG(fraud_flag) * 100.0, 4) AS fraud_rate_pct
            FROM finguard_synthetic.upi_transactions_2024
            GROUP BY hour_of_day
            ORDER BY hour_of_day;

-- [Q59] Synthetic UPI Sender-Bank to Receiver-Bank Corridor Analysis (Top 15 Corridors) (Synthetic UPI 2024 | Bank Corridor Grouping, Inter-Bank vs Intra-Bank)
SELECT
                sender_bank,
                receiver_bank,
                CASE WHEN sender_bank = receiver_bank THEN 'Intra-Bank' ELSE 'Inter-Bank' END AS corridor_type,
                COUNT(*) AS txn_count,
                ROUND(SUM(amount_inr) / 10000000.0, 2) AS total_value_crore,
                SUM(fraud_flag) AS fraud_count,
                ROUND(AVG(fraud_flag) * 100.0, 4) AS fraud_rate_pct
            FROM finguard_synthetic.upi_transactions_2024
            GROUP BY sender_bank, receiver_bank
            ORDER BY total_value_crore DESC
            LIMIT 15;

-- [Q60] Synthetic UPI Age-Group Matrix (Sender Age Group Behaviour) (Synthetic UPI 2024 | Demographic Banding, Aggregation)
SELECT
                sender_age_group,
                COUNT(*) AS txn_count,
                ROUND(AVG(amount_inr), 2) AS avg_amount_inr,
                SUM(fraud_flag) AS fraud_count,
                ROUND(AVG(fraud_flag) * 100.0, 4) AS fraud_rate_pct
            FROM finguard_synthetic.upi_transactions_2024
            GROUP BY sender_age_group
            ORDER BY sender_age_group;

-- [Q61] Synthetic UPI Monthly Volume, Running Total & MoM Change in 2024 (Synthetic UPI 2024 | CTE, Running Total & LAG() Window)
WITH monthly AS (
                SELECT
                    month,
                    COUNT(*) AS txn_count,
                    ROUND(SUM(amount_inr) / 10000000.0, 2) AS value_crore,
                    SUM(fraud_flag) AS fraud_count
                FROM finguard_synthetic.upi_transactions_2024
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

-- [Q62] Synthetic UPI Amount Band Distribution & Fraud Concentration (Synthetic UPI 2024 | Amount Banding, Share of Total Fraud)
SELECT
                amount_band,
                COUNT(*) AS txn_count,
                SUM(fraud_flag) AS fraud_count,
                ROUND(AVG(fraud_flag) * 100.0, 4) AS fraud_rate_pct,
                ROUND(SUM(fraud_flag) * 100.0 / NULLIF(SUM(SUM(fraud_flag)) OVER (), 0), 2) AS share_of_all_fraud_pct
            FROM finguard_synthetic.upi_transactions_2024
            GROUP BY amount_band
            ORDER BY fraud_rate_pct DESC;
