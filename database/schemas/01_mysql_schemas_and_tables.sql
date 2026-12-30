-- FinGuard India 360 — MySQL 8 Dual-Schema DDL
-- Strictly separates official RBI/Parliament tables (`finguard_official`)
-- from synthetic Kaggle CC0 transaction tables (`finguard_synthetic`).

CREATE DATABASE IF NOT EXISTS finguard_official CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE IF NOT EXISTS finguard_synthetic CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- ============================================================================
-- SCHEMA 1: finguard_official (Real Published RBI & Parliament Data)
-- ============================================================================
USE finguard_official;

CREATE TABLE IF NOT EXISTS parliament_bankwise_reported_fraud (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    source_annex VARCHAR(32) NOT NULL,
    bank_name_as_reported VARCHAR(180) NOT NULL,
    financial_year VARCHAR(16) NOT NULL,
    fy_start_year INT NULL,
    fraud_count DECIMAL(14,2) NULL,
    amount_involved_inr_crore DECIMAL(16,2) NULL,
    source_count VARCHAR(32) NULL,
    source_amount VARCHAR(32) NULL,
    answer_date DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS rbi_fraud_by_operation_2004_2025 (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    financial_year VARCHAR(16) NOT NULL,
    fy_start_year INT NULL,
    operation VARCHAR(100) NOT NULL,
    fraud_count DECIMAL(14,2) NULL,
    amount_involved_inr_crore DECIMAL(16,2) NULL,
    source_count VARCHAR(32) NULL,
    source_amount VARCHAR(32) NULL,
    publication_date DATE NOT NULL,
    is_full_year TINYINT(1) NOT NULL,
    is_total_row TINYINT(1) NOT NULL
);

CREATE TABLE IF NOT EXISTS rbi_fraud_by_bank_group_annual_reports (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    annual_report_vintage VARCHAR(16) NOT NULL,
    financial_year VARCHAR(16) NOT NULL,
    fy_start_year INT NULL,
    bank_group VARCHAR(100) NOT NULL,
    fraud_count DECIMAL(14,2) NULL,
    amount_involved_inr_crore DECIMAL(16,2) NULL,
    source_count VARCHAR(32) NULL,
    source_amount VARCHAR(32) NULL,
    is_total_row TINYINT(1) NOT NULL
);

CREATE TABLE IF NOT EXISTS rbi_fraud_by_operation_annual_reports (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    annual_report_vintage VARCHAR(16) NOT NULL,
    financial_year VARCHAR(16) NOT NULL,
    fy_start_year INT NULL,
    operation VARCHAR(120) NOT NULL,
    fraud_count INT NULL,
    amount_involved_inr_crore DECIMAL(16,2) NULL,
    source_count VARCHAR(32) NULL,
    source_amount VARCHAR(32) NULL,
    is_total_row TINYINT(1) NOT NULL
);

CREATE TABLE IF NOT EXISTS rbi_npa_and_advances_by_bank_group (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    bank_group VARCHAR(100) NOT NULL,
    financial_year VARCHAR(16) NOT NULL,
    fy_start_year INT NULL,
    gross_advances_inr_crore BIGINT NOT NULL,
    net_advances_inr_crore BIGINT NOT NULL,
    gross_npa_inr_crore BIGINT NOT NULL,
    gross_npa_pct_gross_advances DECIMAL(6,2) NOT NULL,
    gross_npa_pct_total_assets DECIMAL(6,2) NOT NULL,
    net_npa_inr_crore BIGINT NOT NULL,
    net_npa_pct_net_advances DECIMAL(6,2) NOT NULL,
    net_npa_pct_total_assets DECIMAL(6,2) NOT NULL,
    is_aggregate_group TINYINT(1) NOT NULL,
    provision_coverage_proxy_pct DECIMAL(6,2) NULL
);

CREATE TABLE IF NOT EXISTS rbi_npa_movement_writeoffs_recovery (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    bank_group VARCHAR(32) NOT NULL,
    section VARCHAR(100) NOT NULL,
    metric VARCHAR(120) NOT NULL,
    value DECIMAL(16,2) NOT NULL,
    unit VARCHAR(32) NOT NULL
);

CREATE TABLE IF NOT EXISTS rbi_domestic_payment_fraud_monthly (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    month VARCHAR(7) NOT NULL,
    financial_year VARCHAR(16) NOT NULL,
    fy_start_year INT NULL,
    fraud_volume_lakh DECIMAL(12,4) NOT NULL,
    fraud_value_inr_crore BIGINT NOT NULL,
    one_in_x_payments_fraudulent DECIMAL(14,2) NOT NULL,
    fraud_to_payment_value_bps DECIMAL(8,4) NOT NULL
);

CREATE TABLE IF NOT EXISTS rbi_payment_system_annual (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    financial_year VARCHAR(16) NOT NULL,
    fy_start_year INT NULL,
    payment_system VARCHAR(140) NOT NULL,
    volume_lakh BIGINT NOT NULL,
    value_inr_crore BIGINT NOT NULL,
    avg_txn_value_inr DECIMAL(16,2) NULL
);

CREATE TABLE IF NOT EXISTS rbi_payment_system_monthly_latest (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    month VARCHAR(7) NOT NULL,
    financial_year VARCHAR(16) NOT NULL,
    fy_start_year INT NULL,
    payment_system VARCHAR(100) NOT NULL,
    volume_lakh DECIMAL(14,2) NOT NULL,
    value_inr_crore BIGINT NOT NULL,
    avg_txn_value_inr DECIMAL(16,2) NULL,
    source_vintage_month VARCHAR(7) NOT NULL,
    source_url VARCHAR(255) NOT NULL,
    is_aggregate_row TINYINT(1) NOT NULL
);

CREATE TABLE IF NOT EXISTS rbi_payment_system_monthly_vintages (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    month VARCHAR(7) NOT NULL,
    financial_year VARCHAR(16) NOT NULL,
    fy_start_year INT NULL,
    payment_system VARCHAR(100) NOT NULL,
    volume_lakh DECIMAL(14,2) NOT NULL,
    value_inr_crore BIGINT NOT NULL,
    avg_txn_value_inr DECIMAL(16,2) NULL,
    source_vintage_month VARCHAR(7) NOT NULL,
    source_url VARCHAR(255) NOT NULL,
    is_aggregate_row TINYINT(1) NOT NULL
);

-- ============================================================================
-- SCHEMA 2: finguard_synthetic (Explicitly Labeled Synthetic Datasets)
-- ============================================================================
USE finguard_synthetic;

CREATE TABLE IF NOT EXISTS indian_banking_transactions (
    transaction_id VARCHAR(32) PRIMARY KEY,
    customer_id VARCHAR(32) NOT NULL,
    transaction_date DATE NOT NULL,
    transaction_time VARCHAR(16) NOT NULL,
    timestamp DATETIME NULL,
    year INT NULL,
    month VARCHAR(7) NULL,
    financial_year VARCHAR(16) NULL,
    day_of_week VARCHAR(16) NULL,
    is_weekend TINYINT(1) NOT NULL,
    account_type VARCHAR(40) NOT NULL,
    transaction_type VARCHAR(40) NOT NULL,
    transaction_amount DECIMAL(14,2) NOT NULL,
    amount_band VARCHAR(24) NULL,
    transaction_direction VARCHAR(16) NOT NULL,
    account_balance DECIMAL(16,2) NOT NULL,
    merchant_category VARCHAR(64) NOT NULL,
    state VARCHAR(64) NOT NULL,
    credit_score INT NOT NULL,
    has_loan TINYINT(1) NOT NULL,
    loan_type VARCHAR(40) NULL,
    emi_amount DECIMAL(12,2) NOT NULL,
    transaction_status VARCHAR(24) NOT NULL,
    channel VARCHAR(40) NOT NULL,
    kyc_status VARCHAR(32) NOT NULL,
    is_fraud TINYINT(1) NOT NULL,
    transaction_hour TINYINT NOT NULL,
    is_synthetic TINYINT(1) NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS upi_transactions_2024 (
    transaction_id VARCHAR(32) PRIMARY KEY,
    timestamp DATETIME NOT NULL,
    month VARCHAR(7) NULL,
    financial_year VARCHAR(16) NULL,
    transaction_type VARCHAR(32) NOT NULL,
    merchant_category VARCHAR(64) NOT NULL,
    amount_inr INT NOT NULL,
    amount_band VARCHAR(24) NULL,
    transaction_status VARCHAR(24) NOT NULL,
    sender_age_group VARCHAR(24) NOT NULL,
    receiver_age_group VARCHAR(24) NOT NULL,
    sender_state VARCHAR(64) NOT NULL,
    sender_bank VARCHAR(48) NOT NULL,
    receiver_bank VARCHAR(48) NOT NULL,
    device_type VARCHAR(32) NOT NULL,
    network_type VARCHAR(24) NOT NULL,
    fraud_flag TINYINT(1) NOT NULL,
    hour_of_day TINYINT NOT NULL,
    day_of_week VARCHAR(16) NOT NULL,
    is_weekend TINYINT(1) NOT NULL,
    is_synthetic TINYINT(1) NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS customer_profiles (
    customer_id VARCHAR(32) PRIMARY KEY,
    txn_count INT NOT NULL,
    total_spend_inr DECIMAL(16,2) NOT NULL,
    avg_spend_inr DECIMAL(14,2) NOT NULL,
    max_spend_inr DECIMAL(14,2) NOT NULL,
    std_spend_inr DECIMAL(14,2) NULL,
    avg_account_balance_inr DECIMAL(16,2) NOT NULL,
    avg_credit_score DECIMAL(6,1) NOT NULL,
    has_loan TINYINT(1) NOT NULL,
    avg_emi_inr DECIMAL(12,2) NOT NULL,
    primary_account_type VARCHAR(40) NULL,
    preferred_payment_method VARCHAR(40) NULL,
    preferred_merchant_category VARCHAR(64) NULL,
    primary_state VARCHAR(64) NULL,
    preferred_channel VARCHAR(40) NULL,
    weekend_txn_pct DECIMAL(6,2) NULL,
    synthetic_fraud_txn_count INT NOT NULL,
    synthetic_fraud_rate_pct DECIMAL(8,4) NOT NULL,
    first_txn_ts DATETIME NULL,
    last_txn_ts DATETIME NULL
);

CREATE TABLE IF NOT EXISTS model_evaluations (
    run_id VARCHAR(64) PRIMARY KEY,
    dataset_name VARCHAR(64) NOT NULL,
    model_name VARCHAR(64) NOT NULL,
    model_type VARCHAR(32) NOT NULL,
    split_strategy VARCHAR(48) NOT NULL,
    accuracy DECIMAL(8,5) NULL,
    precision_score DECIMAL(8,5) NULL,
    recall_score DECIMAL(8,5) NULL,
    f1_score DECIMAL(8,5) NULL,
    roc_auc DECIMAL(8,5) NULL,
    pr_auc DECIMAL(8,5) NULL,
    fpr DECIMAL(8,5) NULL,
    fnr DECIMAL(8,5) NULL,
    optimal_threshold DECIMAL(6,4) NULL,
    inference_ms_per_1k DECIMAL(10,3) NULL,
    trained_at_utc DATETIME NOT NULL
);
