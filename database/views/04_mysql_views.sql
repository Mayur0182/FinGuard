-- FinGuard India 360 — MySQL 8 Analytical Views (Power BI & BI Ready)
USE finguard_official;

CREATE OR REPLACE VIEW v_bank_fraud_summary AS
SELECT
    source_annex,
    bank_name_as_reported,
    COUNT(DISTINCT financial_year) AS years_reported,
    SUM(fraud_count) AS total_fraud_count,
    ROUND(SUM(amount_involved_inr_crore), 2) AS total_amount_inr_crore,
    ROUND(SUM(amount_involved_inr_crore) / NULLIF(SUM(fraud_count), 0), 4) AS avg_amount_per_case_crore
FROM parliament_bankwise_reported_fraud
GROUP BY source_annex, bank_name_as_reported;

CREATE OR REPLACE VIEW v_payment_monthly_growth AS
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
FROM rbi_payment_system_monthly_latest;

CREATE OR REPLACE VIEW v_npa_scb_trends AS
SELECT
    financial_year,
    fy_start_year,
    bank_group,
    gross_advances_inr_crore,
    net_advances_inr_crore,
    gross_npa_inr_crore,
    net_npa_inr_crore,
    gross_npa_pct_gross_advances,
    net_npa_pct_net_advances,
    provision_coverage_proxy_pct
FROM rbi_npa_and_advances_by_bank_group;

USE finguard_synthetic;

CREATE OR REPLACE VIEW v_state_upi_summary AS
SELECT
    sender_state AS state,
    COUNT(*) AS txn_count,
    SUM(amount_inr) AS total_value_inr,
    ROUND(AVG(amount_inr), 2) AS avg_txn_value_inr,
    SUM(fraud_flag) AS synthetic_fraud_count,
    ROUND(AVG(fraud_flag) * 100.0, 4) AS synthetic_fraud_rate_pct,
    ROUND(AVG(CASE WHEN transaction_status = 'SUCCESS' THEN 1.0 ELSE 0.0 END) * 100.0, 2) AS success_rate_pct
FROM upi_transactions_2024
GROUP BY sender_state;

CREATE OR REPLACE VIEW v_state_banking_summary AS
SELECT
    state,
    COUNT(*) AS txn_count,
    COUNT(DISTINCT customer_id) AS unique_customers,
    ROUND(SUM(transaction_amount), 2) AS total_value_inr,
    ROUND(AVG(transaction_amount), 2) AS avg_txn_value_inr,
    SUM(is_fraud) AS synthetic_fraud_count,
    ROUND(AVG(is_fraud) * 100.0, 4) AS synthetic_fraud_rate_pct,
    ROUND(AVG(credit_score), 1) AS avg_credit_score
FROM indian_banking_transactions
GROUP BY state;
