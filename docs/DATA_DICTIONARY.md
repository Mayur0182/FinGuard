# FinGuard India 360 — Data Dictionary

Generated automatically by `src/ingestion/etl_pipeline.py` from verified source schemas.
Official RBI/Parliament tables (`official` schema) and Synthetic Kaggle CC0 tables (`synthetic` schema) are strictly separated.

## `parliament_bankwise_reported_fraud` (official_rbi_parliament)
- **Source File**: `parliament_bankwise_reported_fraud.csv`
- **Rows**: 195 (Raw: 195) | **Columns**: 9
- **Completeness**: 98.0627% | **Duplicate Rows**: 0
- **SHA-256 Verified**: `True` (`35ff2bb98f01cdde...`)
- **Notes**: Rajya Sabha Q18 (22 Jul 2025). Frauds >= INR 1 lakh. Blank values reflect source dashes; not coerced to 0.

| Column | Data Type | Missing % |
|---|---|---:|
| `source_annex` | `string` | 0.0000% |
| `bank_name_as_reported` | `string` | 0.0000% |
| `financial_year` | `string` | 0.0000% |
| `fraud_count` | `float64` | 8.7179% |
| `amount_involved_inr_crore` | `float64` | 8.7179% |
| `source_count` | `string` | 0.0000% |
| `source_amount` | `string` | 0.0000% |
| `answer_date` | `string` | 0.0000% |
| `fy_start_year` | `Int64` | 0.0000% |

## `rbi_domestic_payment_fraud_monthly` (official_rbi_parliament)
- **Source File**: `rbi_domestic_payment_fraud_monthly.csv`
- **Rows**: 51 (Raw: 51) | **Columns**: 7
- **Completeness**: 100.0% | **Duplicate Rows**: 0
- **SHA-256 Verified**: `True` (`013317ae4ed08565...`)
- **Notes**: RBI CPFIR monthly domestic payment fraud; system-wide, provisional, excludes attempts.

| Column | Data Type | Missing % |
|---|---|---:|
| `month` | `string` | 0.0000% |
| `fraud_volume_lakh` | `float64` | 0.0000% |
| `fraud_value_inr_crore` | `int64` | 0.0000% |
| `one_in_x_payments_fraudulent` | `float64` | 0.0000% |
| `fraud_to_payment_value_bps` | `float64` | 0.0000% |
| `financial_year` | `string` | 0.0000% |
| `fy_start_year` | `Int64` | 0.0000% |

## `rbi_fraud_by_bank_group_annual_reports` (official_rbi_parliament)
- **Source File**: `rbi_fraud_by_bank_group_annual_reports.csv`
- **Rows**: 48 (Raw: 48) | **Columns**: 9
- **Completeness**: 98.6111% | **Duplicate Rows**: 0
- **SHA-256 Verified**: `True` (`39f1fa300aa0de7a...`)
- **Notes**: RBI Annual Reports 2023-24 & 2025-26 vintages. Do not sum vintages or Total with subgroups.

| Column | Data Type | Missing % |
|---|---|---:|
| `annual_report_vintage` | `string` | 0.0000% |
| `financial_year` | `string` | 0.0000% |
| `bank_group` | `string` | 0.0000% |
| `fraud_count` | `float64` | 2.0833% |
| `amount_involved_inr_crore` | `float64` | 10.4167% |
| `source_count` | `string` | 0.0000% |
| `source_amount` | `string` | 0.0000% |
| `fy_start_year` | `Int64` | 0.0000% |
| `is_total_row` | `bool[pyarrow]` | 0.0000% |

## `rbi_fraud_by_operation_2004_2025` (official_rbi_parliament)
- **Source File**: `rbi_fraud_by_operation_2004_2025.csv`
- **Rows**: 264 (Raw: 264) | **Columns**: 10
- **Completeness**: 99.9242% | **Duplicate Rows**: 0
- **SHA-256 Verified**: `True` (`a7d487c061ec5ddc...`)
- **Notes**: FY 2004-05 to FY 2024-25 full years + partial FY 2025-26 (through Sep 2025). Do not sum Total with operations.

| Column | Data Type | Missing % |
|---|---|---:|
| `financial_year` | `string` | 0.0000% |
| `operation` | `string` | 0.0000% |
| `fraud_count` | `float64` | 0.3788% |
| `amount_involved_inr_crore` | `float64` | 0.3788% |
| `source_count` | `string` | 0.0000% |
| `source_amount` | `string` | 0.0000% |
| `publication_date` | `string` | 0.0000% |
| `is_full_year` | `int64` | 0.0000% |
| `fy_start_year` | `Int64` | 0.0000% |
| `is_total_row` | `bool[pyarrow]` | 0.0000% |

## `rbi_fraud_by_operation_annual_reports` (official_rbi_parliament)
- **Source File**: `rbi_fraud_by_operation_annual_reports.csv`
- **Rows**: 66 (Raw: 66) | **Columns**: 9
- **Completeness**: 99.8316% | **Duplicate Rows**: 0
- **SHA-256 Verified**: `True` (`c0c9aca7908d5541...`)
- **Notes**: Separate reporting vintages (2023-24 vs 2025-26). Do not sum vintages or Total with operations.

| Column | Data Type | Missing % |
|---|---|---:|
| `annual_report_vintage` | `string` | 0.0000% |
| `financial_year` | `string` | 0.0000% |
| `operation` | `string` | 0.0000% |
| `fraud_count` | `int64` | 0.0000% |
| `amount_involved_inr_crore` | `float64` | 1.5152% |
| `source_count` | `string` | 0.0000% |
| `source_amount` | `string` | 0.0000% |
| `fy_start_year` | `Int64` | 0.0000% |
| `is_total_row` | `bool[pyarrow]` | 0.0000% |

## `rbi_npa_and_advances_by_bank_group` (official_rbi_parliament)
- **Source File**: `rbi_npa_and_advances_by_bank_group.csv`
- **Rows**: 55 (Raw: 55) | **Columns**: 13
- **Completeness**: 100.0% | **Duplicate Rows**: 0
- **SHA-256 Verified**: `True` (`86c28ea0d073bf08...`)
- **Notes**: RBI Handbook Table 50 (FY 2013-14 to FY 2024-25 provisional). Portfolio-level metrics only.

| Column | Data Type | Missing % |
|---|---|---:|
| `bank_group` | `string` | 0.0000% |
| `financial_year` | `string` | 0.0000% |
| `gross_advances_inr_crore` | `int64` | 0.0000% |
| `net_advances_inr_crore` | `int64` | 0.0000% |
| `gross_npa_inr_crore` | `int64` | 0.0000% |
| `gross_npa_pct_gross_advances` | `float64` | 0.0000% |
| `gross_npa_pct_total_assets` | `float64` | 0.0000% |
| `net_npa_inr_crore` | `int64` | 0.0000% |
| `net_npa_pct_net_advances` | `float64` | 0.0000% |
| `net_npa_pct_total_assets` | `float64` | 0.0000% |
| `fy_start_year` | `Int64` | 0.0000% |
| `is_aggregate_group` | `bool[pyarrow]` | 0.0000% |
| `provision_coverage_proxy_pct` | `float64` | 0.0000% |

## `rbi_npa_movement_writeoffs_recovery` (official_rbi_parliament)
- **Source File**: `rbi_npa_movement_writeoffs_recovery.csv`
- **Rows**: 70 (Raw: 70) | **Columns**: 5
- **Completeness**: 100.0% | **Duplicate Rows**: 0
- **SHA-256 Verified**: `True` (`511291c40334820e...`)
- **Notes**: RBI Table IV.9 NPA movement (Opening, Additions, Reductions: Recovered/Upgradations/Written-off, Closing).

| Column | Data Type | Missing % |
|---|---|---:|
| `bank_group` | `string` | 0.0000% |
| `section` | `string` | 0.0000% |
| `metric` | `string` | 0.0000% |
| `value` | `float64` | 0.0000% |
| `unit` | `string` | 0.0000% |

## `rbi_payment_system_annual` (official_rbi_parliament)
- **Source File**: `rbi_payment_system_annual.csv`
- **Rows**: 115 (Raw: 115) | **Columns**: 6
- **Completeness**: 98.5507% | **Duplicate Rows**: 0
- **SHA-256 Verified**: `True` (`87ec7b956e627db2...`)
- **Notes**: RBI Handbook Table 58 (FY 2021-22 to FY 2025-26). Hierarchical categories overlap; do not double count.

| Column | Data Type | Missing % |
|---|---|---:|
| `financial_year` | `string` | 0.0000% |
| `payment_system` | `string` | 0.0000% |
| `volume_lakh` | `int64` | 0.0000% |
| `value_inr_crore` | `int64` | 0.0000% |
| `fy_start_year` | `Int64` | 0.0000% |
| `avg_txn_value_inr` | `float64` | 8.6957% |

## `rbi_payment_system_monthly_latest` (official_rbi_parliament)
- **Source File**: `rbi_payment_system_monthly_latest.csv`
- **Rows**: 288 (Raw: 288) | **Columns**: 10
- **Completeness**: 100.0% | **Duplicate Rows**: 0
- **SHA-256 Verified**: `True` (`58615a758137bbd5...`)
- **Notes**: Latest observed RBI PSI vintage per (month, payment_system). Total Digital Payments overlaps components.

| Column | Data Type | Missing % |
|---|---|---:|
| `month` | `string` | 0.0000% |
| `payment_system` | `string` | 0.0000% |
| `volume_lakh` | `float64` | 0.0000% |
| `value_inr_crore` | `int64` | 0.0000% |
| `source_vintage_month` | `string` | 0.0000% |
| `source_url` | `string` | 0.0000% |
| `financial_year` | `string` | 0.0000% |
| `fy_start_year` | `Int64` | 0.0000% |
| `avg_txn_value_inr` | `float64` | 0.0000% |
| `is_aggregate_row` | `bool[pyarrow]` | 0.0000% |

## `rbi_payment_system_monthly_vintages` (official_rbi_parliament)
- **Source File**: `rbi_payment_system_monthly_vintages.csv`
- **Rows**: 576 (Raw: 576) | **Columns**: 10
- **Completeness**: 100.0% | **Duplicate Rows**: 0
- **SHA-256 Verified**: `True` (`fc40652f1133370f...`)
- **Notes**: 24 monthly publication snapshots preserving revisions. Intentionally repeats months across vintages.

| Column | Data Type | Missing % |
|---|---|---:|
| `month` | `string` | 0.0000% |
| `payment_system` | `string` | 0.0000% |
| `volume_lakh` | `float64` | 0.0000% |
| `value_inr_crore` | `int64` | 0.0000% |
| `source_vintage_month` | `string` | 0.0000% |
| `source_url` | `string` | 0.0000% |
| `financial_year` | `string` | 0.0000% |
| `fy_start_year` | `Int64` | 0.0000% |
| `avg_txn_value_inr` | `float64` | 0.0000% |
| `is_aggregate_row` | `bool[pyarrow]` | 0.0000% |

## `indian_banking_transactions` (synthetic_kaggle_cc0)
- **Source File**: `indian_banking_transactions.csv`
- **Rows**: 550,000 (Raw: 550,000) | **Columns**: 28
- **Completeness**: 100.0% | **Duplicate Rows**: 0
- **SHA-256 Verified**: `True` (`995498d3efc3813d...`)
- **Notes**: SYNTHETIC Kaggle CC0 dataset (2019-2024, 550,000 rows). Not real Indian bank transactions.

| Column | Data Type | Missing % |
|---|---|---:|
| `transaction_id` | `string` | 0.0000% |
| `customer_id` | `string` | 0.0000% |
| `transaction_date` | `string` | 0.0000% |
| `transaction_time` | `string` | 0.0000% |
| `account_type` | `string` | 0.0000% |
| `transaction_type` | `string` | 0.0000% |
| `transaction_amount` | `float64` | 0.0000% |
| `transaction_direction` | `string` | 0.0000% |
| `account_balance` | `float64` | 0.0000% |
| `merchant_category` | `string` | 0.0000% |
| `state` | `string` | 0.0000% |
| `credit_score` | `int64` | 0.0000% |
| `has_loan` | `int64` | 0.0000% |
| `loan_type` | `string` | 0.0000% |
| `emi_amount` | `float64` | 0.0000% |
| `transaction_status` | `string` | 0.0000% |
| `channel` | `string` | 0.0000% |
| `kyc_status` | `string` | 0.0000% |
| `is_fraud` | `int64` | 0.0000% |
| `transaction_hour` | `int64` | 0.0000% |
| `timestamp` | `datetime64[us]` | 0.0000% |
| `year` | `Int32` | 0.0000% |
| `month` | `str` | 0.0000% |
| `financial_year` | `str` | 0.0000% |
| `day_of_week` | `str` | 0.0000% |
| `is_weekend` | `int8` | 0.0000% |
| `amount_band` | `str` | 0.0000% |
| `is_synthetic` | `bool` | 0.0000% |

## `upi_transactions_2024` (synthetic_kaggle_cc0)
- **Source File**: `upi_transactions_2024.csv`
- **Rows**: 250,000 (Raw: 250,000) | **Columns**: 21
- **Completeness**: 100.0% | **Duplicate Rows**: 0
- **SHA-256 Verified**: `True` (`8e46a45fd12c3e9e...`)
- **Notes**: SYNTHETIC Kaggle CC0 dataset (2024, 250,000 rows). Not real NPCI/bank UPI transactions.

| Column | Data Type | Missing % |
|---|---|---:|
| `transaction_id` | `string` | 0.0000% |
| `timestamp` | `datetime64[us]` | 0.0000% |
| `transaction_type` | `string` | 0.0000% |
| `merchant_category` | `string` | 0.0000% |
| `amount_inr` | `int64` | 0.0000% |
| `transaction_status` | `string` | 0.0000% |
| `sender_age_group` | `string` | 0.0000% |
| `receiver_age_group` | `string` | 0.0000% |
| `sender_state` | `string` | 0.0000% |
| `sender_bank` | `string` | 0.0000% |
| `receiver_bank` | `string` | 0.0000% |
| `device_type` | `string` | 0.0000% |
| `network_type` | `string` | 0.0000% |
| `fraud_flag` | `int64` | 0.0000% |
| `hour_of_day` | `int64` | 0.0000% |
| `day_of_week` | `string` | 0.0000% |
| `is_weekend` | `int64` | 0.0000% |
| `month` | `str` | 0.0000% |
| `financial_year` | `str` | 0.0000% |
| `amount_band` | `str` | 0.0000% |
| `is_synthetic` | `bool` | 0.0000% |
