-- FinGuard India 360 — MySQL 8 CSV Import Script
-- Run from FinGuard-India-360 repository root after running `python src/ingestion/etl_pipeline.py`
-- Ensure `local_infile=1` is enabled on MySQL server and client.

USE finguard_official;

LOAD DATA LOCAL INFILE 'data/processed/official/parliament_bankwise_reported_fraud.csv'
INTO TABLE parliament_bankwise_reported_fraud
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n' IGNORE 1 ROWS
(source_annex, bank_name_as_reported, financial_year, @fc, @amt, source_count, source_amount, answer_date, fy_start_year)
SET fraud_count = NULLIF(@fc, ''), amount_involved_inr_crore = NULLIF(@amt, '');

LOAD DATA LOCAL INFILE 'data/processed/official/rbi_domestic_payment_fraud_monthly.csv'
INTO TABLE rbi_domestic_payment_fraud_monthly
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n' IGNORE 1 ROWS
(month, fraud_volume_lakh, fraud_value_inr_crore, one_in_x_payments_fraudulent, fraud_to_payment_value_bps, financial_year, fy_start_year);

LOAD DATA LOCAL INFILE 'data/processed/official/rbi_npa_and_advances_by_bank_group.csv'
INTO TABLE rbi_npa_and_advances_by_bank_group
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n' IGNORE 1 ROWS
(bank_group, financial_year, gross_advances_inr_crore, net_advances_inr_crore, gross_npa_inr_crore,
 gross_npa_pct_gross_advances, gross_npa_pct_total_assets, net_npa_inr_crore, net_npa_pct_net_advances,
 net_npa_pct_total_assets, fy_start_year, is_aggregate_group, provision_coverage_proxy_pct);

LOAD DATA LOCAL INFILE 'data/processed/official/rbi_payment_system_monthly_latest.csv'
INTO TABLE rbi_payment_system_monthly_latest
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n' IGNORE 1 ROWS
(month, payment_system, volume_lakh, value_inr_crore, source_vintage_month, source_url, financial_year, fy_start_year, avg_txn_value_inr, is_aggregate_row);
