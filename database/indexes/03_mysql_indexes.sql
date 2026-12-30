-- FinGuard India 360 — MySQL 8 Index Definitions
-- Optimizes time-series, bank-group, state-wise, and fraud analytical queries.

USE finguard_official;
CREATE INDEX idx_parl_bank_fy ON parliament_bankwise_reported_fraud (bank_name_as_reported, financial_year);
CREATE INDEX idx_parl_annex_fy ON parliament_bankwise_reported_fraud (source_annex, financial_year);
CREATE INDEX idx_fraud_op_fy ON rbi_fraud_by_operation_2004_2025 (fy_start_year, operation, is_total_row);
CREATE INDEX idx_fraud_bg_vintage ON rbi_fraud_by_bank_group_annual_reports (annual_report_vintage, financial_year, bank_group);
CREATE INDEX idx_npa_bg_fy ON rbi_npa_and_advances_by_bank_group (bank_group, fy_start_year);
CREATE INDEX idx_npa_mov_bg ON rbi_npa_movement_writeoffs_recovery (bank_group, section, metric);
CREATE INDEX idx_cpfir_month ON rbi_domestic_payment_fraud_monthly (month, financial_year);
CREATE INDEX idx_pay_ann_sys_fy ON rbi_payment_system_annual (payment_system, fy_start_year);
CREATE INDEX idx_pay_mon_sys_m ON rbi_payment_system_monthly_latest (payment_system, month);
CREATE INDEX idx_pay_vint_sys_m ON rbi_payment_system_monthly_vintages (payment_system, month, source_vintage_month);

USE finguard_synthetic;
CREATE INDEX idx_bank_cust_date ON indian_banking_transactions (customer_id, transaction_date);
CREATE INDEX idx_bank_state_fraud ON indian_banking_transactions (state, is_fraud, transaction_type);
CREATE INDEX idx_bank_month_fraud ON indian_banking_transactions (month, is_fraud);
CREATE INDEX idx_bank_channel_cat ON indian_banking_transactions (channel, merchant_category);
CREATE INDEX idx_upi_state_fraud ON upi_transactions_2024 (sender_state, fraud_flag, transaction_type);
CREATE INDEX idx_upi_hour_weekend ON upi_transactions_2024 (hour_of_day, is_weekend, fraud_flag);
CREATE INDEX idx_upi_banks ON upi_transactions_2024 (sender_bank, receiver_bank);
CREATE INDEX idx_cust_state_spend ON customer_profiles (primary_state, total_spend_inr);
