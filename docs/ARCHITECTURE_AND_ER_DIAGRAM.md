# FinGuard India 360 — System Architecture & Entity-Relationship Diagram

## 1. End-to-End Platform Architecture

```mermaid
flowchart LR
    subgraph Raw["Raw Immutable Sources"]
        A1["Official RBI & Parliament ZIP\n(10 CSVs + 31 Snapshots)"]
        A2["Synthetic Indian Txns ZIP\n(550K Banking + 250K UPI)"]
    end

    subgraph ETL["Data Engineering & Quality"]
        B1["SHA-256 Checksum & Schema Validator"]
        B2["Indian FY & Unit Normalizer\n(INR, Lakh, Crore, bps)"]
        B3["Parquet Columnar Storage"]
    end

    subgraph DB["Dual-Schema Analytical Database"]
        C1["official / finguard_official\n(10 RBI & Parliament Tables)"]
        C2["synthetic / finguard_synthetic\n(Banking, UPI, Customers, ML Evals)"]
    end

    subgraph Analytics["Analytics, ML & XAI"]
        D1["62 Verified SQL Queries"]
        D2["9 Statistical Hypothesis Tests"]
        D3["Fraud ML (14 Models) + SHAP + MLflow"]
        D4["Customer Clustering (K-Means + PCA)"]
        D5["RBI Forecasting + Rolling Backtests"]
    end

    subgraph Serving["Serving & Presentation"]
        E1["FastAPI REST API + OpenAPI"]
        E2["React + TypeScript + Tailwind SPA\n(16 Interactive Modules)"]
        E3["Power BI 8-Page Export Suite\n(13 CSVs + DAX + Theme JSON)"]
    end

    A1 --> B1
    A2 --> B1
    B1 --> B2 --> B3
    B3 --> C1
    B3 --> C2
    C1 --> D1
    C2 --> D1
    C1 --> D2
    C2 --> D2
    C2 --> D3
    C2 --> D4
    C1 --> D5
    D1 --> E1
    D2 --> E1
    D3 --> E1
    D4 --> E1
    D5 --> E1
    E1 --> E2
    C1 --> E3
    C2 --> E3
```

## 2. Dual-Schema Entity-Relationship Diagram (Genuine Relationships Only)

> **Integrity Rule**: `finguard_official` and `finguard_synthetic` are **never joined** on arbitrary customer IDs. Within `finguard_synthetic`, `indian_banking_transactions` and `upi_transactions_2024` are independent simulations with no shared foreign key; only `customer_profiles` has a genuine 1-to-many relationship with `indian_banking_transactions` via `customer_id`.

```mermaid
erDiagram
    %% SCHEMA: finguard_synthetic (Genuine Relationships Only)
    CUSTOMER_PROFILES ||--o{ INDIAN_BANKING_TRANSACTIONS : "customer_id (1:N)"
    CUSTOMER_PROFILES {
        varchar customer_id PK
        int txn_count
        decimal total_spend_inr
        decimal avg_account_balance_inr
        decimal avg_credit_score
        tinyint has_loan
        varchar primary_state
    }
    INDIAN_BANKING_TRANSACTIONS {
        varchar transaction_id PK
        varchar customer_id FK
        datetime timestamp
        decimal transaction_amount
        varchar transaction_type
        varchar channel
        varchar state
        tinyint is_fraud
    }
    UPI_TRANSACTIONS_2024 {
        varchar transaction_id PK
        datetime timestamp
        int amount_inr
        varchar transaction_type
        varchar sender_state
        varchar sender_bank
        varchar receiver_bank
        tinyint fraud_flag
    }
    MODEL_EVALUATIONS {
        varchar run_id PK
        varchar dataset_name
        varchar model_name
        decimal pr_auc
        decimal roc_auc
        decimal f1_score
    }

    %% SCHEMA: finguard_official (Independent Macro & Regulatory Tables)
    PARLIAMENT_BANKWISE_REPORTED_FRAUD {
        bigint id PK
        varchar source_annex
        varchar bank_name_as_reported
        varchar financial_year
        decimal fraud_count
        decimal amount_involved_inr_crore
    }
    RBI_FRAUD_BY_OPERATION_2004_2025 {
        bigint id PK
        varchar financial_year
        varchar operation
        decimal fraud_count
        decimal amount_involved_inr_crore
        tinyint is_full_year
        tinyint is_total_row
    }
    RBI_NPA_AND_ADVANCES_BY_BANK_GROUP {
        bigint id PK
        varchar bank_group
        varchar financial_year
        bigint gross_advances_inr_crore
        bigint gross_npa_inr_crore
        decimal gross_npa_pct_gross_advances
        decimal net_npa_pct_net_advances
    }
    RBI_PAYMENT_SYSTEM_MONTHLY_LATEST {
        bigint id PK
        varchar month
        varchar payment_system
        decimal volume_lakh
        bigint value_inr_crore
        decimal avg_txn_value_inr
    }
```
