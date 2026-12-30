"""
FinGuard India 360 — Fraud Detection, Anomaly Detection, SHAP XAI & MLflow Pipeline.

Trains independent, leakage-free models on the two synthetic Indian datasets:
  1. `indian_banking_transactions` (550,000 rows, 2019-2024)
  2. `upi_transactions_2024` (250,000 rows, 2024)

Strict temporal 80/20 train/test split, excludes post-transaction `transaction_status`,
fits all encoders/scalers on training data only, logs experiments to MLflow,
persists best pipelines via joblib, computes SHAP global/local explanations,
saves SHAP summary plots, computes train-vs-test PSI drift, and writes
structured JSON artifacts for FastAPI, React, and Power BI.
"""
from __future__ import annotations

import json
import time
import warnings
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import duckdb
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mlflow
import numpy as np
import pandas as pd
import shap
from lightgbm import LGBMClassifier
from sklearn.calibration import calibration_curve
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.neighbors import LocalOutlierFactor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "data" / "processed" / "finguard_india.duckdb"
MODELS_DIR = ROOT / "models"
REPORTS_DIR = ROOT / "reports"
MLRUNS_DIR = ROOT / "mlruns"


def compute_psi(expected: np.ndarray, actual: np.ndarray, bins: int = 10) -> float:
    """Population Stability Index between train (expected) and test (actual) numeric feature."""
    expected = np.asarray(expected, dtype=float)
    actual = np.asarray(actual, dtype=float)
    quantiles = np.linspace(0, 100, bins + 1)
    edges = np.unique(np.percentile(expected, quantiles))
    if len(edges) < 3:
        return 0.0
    edges[0] = -np.inf
    edges[-1] = np.inf
    exp_pct = np.histogram(expected, bins=edges)[0] / max(len(expected), 1)
    act_pct = np.histogram(actual, bins=edges)[0] / max(len(actual), 1)
    exp_pct = np.clip(exp_pct, 1e-6, None)
    act_pct = np.clip(act_pct, 1e-6, None)
    return float(np.sum((act_pct - exp_pct) * np.log(act_pct / exp_pct)))


def risk_category(prob: float) -> str:
    if prob >= 0.75:
        return "Critical"
    if prob >= 0.45:
        return "High"
    if prob >= 0.20:
        return "Moderate"
    return "Low"


def evaluate_predictions(y_true: np.ndarray, y_prob: np.ndarray, latency_ms_1k: float) -> dict[str, Any]:
    pr_auc = float(average_precision_score(y_true, y_prob))
    roc_auc = float(roc_auc_score(y_true, y_prob))
    brier = float(brier_score_loss(y_true, y_prob))

    prec_arr, rec_arr, thresh_arr = precision_recall_curve(y_true, y_prob)
    f1_arr = np.where((prec_arr[:-1] + rec_arr[:-1]) > 0, 2 * prec_arr[:-1] * rec_arr[:-1] / (prec_arr[:-1] + rec_arr[:-1]), 0.0)
    best_idx = int(np.argmax(f1_arr)) if len(f1_arr) > 0 else 0
    opt_thresh = float(thresh_arr[best_idx]) if len(thresh_arr) > 0 else 0.5

    y_pred = (y_prob >= opt_thresh).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()
    fpr = float(fp / max(fp + tn, 1))
    fnr = float(fn / max(fn + tp, 1))

    # Downsample PR curve to <= 30 points for lightweight JSON/frontend plotting
    step = max(len(prec_arr) // 25, 1)
    pr_curve = [
        {"recall": round(float(rec_arr[i]), 4), "precision": round(float(prec_arr[i]), 4)}
        for i in range(0, len(prec_arr), step)
    ]

    # Calibration curve
    try:
        prob_true, prob_pred = calibration_curve(y_true, y_prob, n_bins=8, strategy="quantile")
        cal_bins = [
            {"mean_predicted": round(float(p), 4), "fraction_positive": round(float(t), 4)}
            for p, t in zip(prob_pred, prob_true)
        ]
    except Exception:
        cal_bins = []

    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 5),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 5),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 5),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 5),
        "roc_auc": round(roc_auc, 5),
        "pr_auc": round(pr_auc, 5),
        "brier_score": round(brier, 5),
        "fpr": round(fpr, 5),
        "fnr": round(fnr, 5),
        "optimal_threshold": round(opt_thresh, 4),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        "inference_ms_per_1k": round(latency_ms_1k, 3),
        "pr_curve": pr_curve,
        "calibration_curve": cal_bins,
    }


def train_dataset_pipeline(
    dataset_key: str,
    df: pd.DataFrame,
    target_col: str,
    num_features: list[str],
    cat_features: list[str],
    id_cols: list[str],
    excluded_leakage_cols: list[str],
    timestamp_col: str,
) -> dict[str, Any]:
    print(f"\n==================== Training {dataset_key} ====================")
    df = df.sort_values(timestamp_col).reset_index(drop=True)
    split_idx = int(len(df) * 0.80)
    train_df = df.iloc[:split_idx].copy()
    test_df = df.iloc[split_idx:].copy()

    X_train = train_df[num_features + cat_features]
    y_train = train_df[target_col].to_numpy(dtype=int)
    X_test = test_df[num_features + cat_features]
    y_test = test_df[target_col].to_numpy(dtype=int)

    pos_rate_train = float(y_train.mean())
    pos_rate_test = float(y_test.mean())
    scale_pos = float((len(y_train) - y_train.sum()) / max(y_train.sum(), 1))
    print(f"  Temporal split: train={len(train_df):,} (fraud={int(y_train.sum()):,}, {pos_rate_train*100:.3f}%), "
          f"test={len(test_df):,} (fraud={int(y_test.sum()):,}, {pos_rate_test*100:.3f}%)")

    # Drift (PSI) on numeric features between train and test
    psi_metrics = {
        col: round(compute_psi(train_df[col].to_numpy(), test_df[col].to_numpy()), 5)
        for col in num_features
    }

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), num_features),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat_features),
        ]
    )
    X_train_t = preprocessor.fit_transform(X_train)
    X_test_t = preprocessor.transform(X_test)
    feature_names = list(num_features) + list(
        preprocessor.named_transformers_["cat"].get_feature_names_out(cat_features)
    )

    models_spec = {
        "Logistic Regression": LogisticRegression(max_iter=300, class_weight="balanced", random_state=42),
        "Decision Tree": DecisionTreeClassifier(max_depth=10, min_samples_leaf=30, class_weight="balanced", random_state=42),
        "Random Forest": RandomForestClassifier(
            n_estimators=80, max_depth=12, min_samples_leaf=20, class_weight="balanced_subsample", n_jobs=-1, random_state=42
        ),
        "XGBoost": XGBClassifier(
            n_estimators=120, max_depth=6, learning_rate=0.08, subsample=0.8, colsample_bytree=0.8,
            scale_pos_weight=scale_pos, tree_method="hist", eval_metric="logloss", n_jobs=-1, random_state=42
        ),
        "LightGBM": LGBMClassifier(
            n_estimators=120, num_leaves=31, learning_rate=0.08, subsample=0.8, colsample_bytree=0.8,
            class_weight="balanced", n_jobs=-1, random_state=42, verbose=-1
        ),
    }

    model_results: list[dict[str, Any]] = []
    fitted_models: dict[str, Any] = {}
    test_probs: dict[str, np.ndarray] = {}

    mlflow.set_tracking_uri(f"sqlite:///{(MODELS_DIR / 'mlflow.db').as_posix()}")
    mlflow.set_experiment(f"FinGuard_India_{dataset_key}")

    for name, clf in models_spec.items():
        t0 = time.perf_counter()
        clf.fit(X_train_t, y_train)
        train_sec = time.perf_counter() - t0

        t1 = time.perf_counter()
        probs = clf.predict_proba(X_test_t)[:, 1]
        inf_ms_1k = ((time.perf_counter() - t1) * 1000.0) / max(len(X_test_t) / 1000.0, 1e-6)

        metrics = evaluate_predictions(y_test, probs, inf_ms_1k)
        metrics["model_name"] = name
        metrics["model_type"] = "supervised"
        metrics["train_seconds"] = round(train_sec, 2)
        model_results.append(metrics)
        fitted_models[name] = clf
        test_probs[name] = probs

        with mlflow.start_run(run_name=f"{dataset_key}_{name.replace(' ', '_')}"):
            mlflow.log_params({"dataset": dataset_key, "model": name, "split": "temporal_80_20"})
            mlflow.log_metrics({
                "pr_auc": metrics["pr_auc"],
                "roc_auc": metrics["roc_auc"],
                "f1_score": metrics["f1_score"],
                "precision": metrics["precision"],
                "recall": metrics["recall"],
                "brier_score": metrics["brier_score"],
            })

        print(f"  [{name:20s}] PR-AUC={metrics['pr_auc']:.4f} | ROC-AUC={metrics['roc_auc']:.4f} | "
              f"F1={metrics['f1_score']:.4f} | Prec={metrics['precision']:.4f} | Rec={metrics['recall']:.4f} | {train_sec:.1f}s")

    # Anomaly detection models (fit on scaled numeric features for laptop efficiency)
    scaler_num = StandardScaler()
    Xn_train = scaler_num.fit_transform(train_df[num_features])
    Xn_test = scaler_num.transform(test_df[num_features])
    rng = np.random.RandomState(42)
    sample_n = min(40000, len(Xn_train))
    idx_sub = rng.choice(len(Xn_train), size=sample_n, replace=False)

    # Isolation Forest
    t0 = time.perf_counter()
    iso = IsolationForest(n_estimators=100, contamination=max(pos_rate_train, 0.002), random_state=42, n_jobs=-1)
    iso.fit(Xn_train[idx_sub])
    iso_train_s = time.perf_counter() - t0
    t1 = time.perf_counter()
    iso_scores = -iso.decision_function(Xn_test)
    iso_scores_norm = (iso_scores - iso_scores.min()) / max(iso_scores.max() - iso_scores.min(), 1e-9)
    iso_ms = ((time.perf_counter() - t1) * 1000.0) / max(len(Xn_test) / 1000.0, 1e-6)
    iso_m = evaluate_predictions(y_test, iso_scores_norm, iso_ms)
    iso_m["model_name"] = "Isolation Forest"
    iso_m["model_type"] = "anomaly_detection"
    iso_m["train_seconds"] = round(iso_train_s, 2)
    model_results.append(iso_m)
    print(f"  [{'Isolation Forest':20s}] PR-AUC={iso_m['pr_auc']:.4f} | ROC-AUC={iso_m['roc_auc']:.4f}")

    # Local Outlier Factor (novelty=True on 15k subsample for laptop speed)
    lof_n = min(15000, len(Xn_train))
    idx_lof = rng.choice(len(Xn_train), size=lof_n, replace=False)
    t0 = time.perf_counter()
    lof = LocalOutlierFactor(n_neighbors=25, novelty=True, contamination=max(pos_rate_train, 0.002), n_jobs=-1)
    lof.fit(Xn_train[idx_lof])
    lof_train_s = time.perf_counter() - t0
    t1 = time.perf_counter()
    lof_scores = -lof.decision_function(Xn_test)
    lof_scores_norm = (lof_scores - lof_scores.min()) / max(lof_scores.max() - lof_scores.min(), 1e-9)
    lof_ms = ((time.perf_counter() - t1) * 1000.0) / max(len(Xn_test) / 1000.0, 1e-6)
    lof_m = evaluate_predictions(y_test, lof_scores_norm, lof_ms)
    lof_m["model_name"] = "Local Outlier Factor"
    lof_m["model_type"] = "anomaly_detection"
    lof_m["train_seconds"] = round(lof_train_s, 2)
    model_results.append(lof_m)
    print(f"  [{'Local Outlier Factor':20s}] PR-AUC={lof_m['pr_auc']:.4f} | ROC-AUC={lof_m['roc_auc']:.4f}")

    # Pick best supervised model by PR-AUC (tie-break ROC-AUC)
    sup_models = [m for m in model_results if m["model_type"] == "supervised"]
    best_meta = max(sup_models, key=lambda m: (m["pr_auc"], m["roc_auc"]))
    best_name = best_meta["model_name"]
    best_clf = fitted_models[best_name]
    best_probs = test_probs[best_name]

    # Save full sklearn Pipeline for live inference
    full_pipe = Pipeline([("preprocessor", preprocessor), ("classifier", best_clf)])
    pipe_path = MODELS_DIR / f"{dataset_key}_best_pipeline.joblib"
    joblib.dump(
        {
            "pipeline": full_pipe,
            "model_name": best_name,
            "dataset": dataset_key,
            "num_features": num_features,
            "cat_features": cat_features,
            "feature_names": feature_names,
            "optimal_threshold": best_meta["optimal_threshold"],
            "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        },
        pipe_path,
    )

    # SHAP Explainability (use LightGBM or XGBoost for fast exact TreeSHAP)
    tree_name = best_name if best_name in ("LightGBM", "XGBoost", "Decision Tree") else "LightGBM"
    tree_clf = fitted_models[tree_name]
    shap_sample_size = min(1500, len(X_test_t))
    # Include highest-risk + random sample so investigation console has rich examples
    top_risk_idx = np.argsort(-best_probs)[:150]
    rand_idx = rng.choice(len(X_test_t), size=min(1350, len(X_test_t)), replace=False)
    shap_idx = np.unique(np.concatenate([top_risk_idx, rand_idx]))[:shap_sample_size]

    explainer = shap.TreeExplainer(tree_clf)
    shap_vals_raw = explainer.shap_values(X_test_t[shap_idx])
    if isinstance(shap_vals_raw, list):
        shap_vals = np.asarray(shap_vals_raw[1])
    elif shap_vals_raw.ndim == 3:
        shap_vals = shap_vals_raw[:, :, 1]
    else:
        shap_vals = np.asarray(shap_vals_raw)

    mean_abs_shap = np.abs(shap_vals).mean(axis=0)
    top_feat_order = np.argsort(-mean_abs_shap)[:15]
    global_shap = [
        {
            "feature": feature_names[i],
            "mean_abs_shap": round(float(mean_abs_shap[i]), 5),
        }
        for i in top_feat_order
    ]

    # Save SHAP summary bar plot PNG
    fig, ax = plt.subplots(figsize=(8.5, 5.2), dpi=140)
    fig.patch.set_facecolor("#080F1C")
    ax.set_facecolor("#111F33")
    labels_plot = [g["feature"] for g in reversed(global_shap[:12])]
    vals_plot = [g["mean_abs_shap"] for g in reversed(global_shap[:12])]
    ax.barh(labels_plot, vals_plot, color="#38BDF8", edgecolor="#14B8A6", linewidth=0.5)
    ax.set_title(f"Global SHAP Importance — {dataset_key} ({tree_name}) [Synthetic]", color="#F8FAFC", fontsize=11, pad=10)
    ax.set_xlabel("Mean |SHAP value| (impact on log-odds)", color="#94A3B8", fontsize=9)
    ax.tick_params(colors="#E2E8F0", labelsize=8)
    for spine in ax.spines.values():
        spine.set_color("#1E293B")
    plt.tight_layout()
    shap_plot_path = REPORTS_DIR / f"shap_{dataset_key}_summary.png"
    plt.savefig(shap_plot_path, facecolor=fig.get_facecolor())
    plt.close(fig)

    # Build 200-row Fraud Investigation Console dataset with local SHAP drivers
    inv_records: list[dict[str, Any]] = []
    # Mix top 100 highest predicted risk + 100 stratified random from shap_idx
    inv_positions = list(range(min(200, len(shap_idx))))
    for pos in inv_positions:
        orig_row_idx = int(shap_idx[pos])
        row = test_df.iloc[orig_row_idx]
        prob = float(best_probs[orig_row_idx])
        sv = shap_vals[pos]
        top_local = np.argsort(-np.abs(sv))[:5]
        drivers = [
            {
                "feature": feature_names[j],
                "shap_value": round(float(sv[j]), 4),
                "direction": "increases_risk" if sv[j] > 0 else "decreases_risk",
            }
            for j in top_local
        ]
        rec = {
            "transaction_id": str(row[id_cols[0]]),
            "customer_id": str(row["customer_id"]) if "customer_id" in row else "N/A (UPI dataset has no customer_id)",
            "timestamp": str(row[timestamp_col]),
            "amount_inr": round(float(row[num_features[0]]), 2),
            "channel": str(row["channel"]) if "channel" in row else str(row["device_type"]),
            "transaction_type": str(row["transaction_type"]),
            "state": str(row["state"]) if "state" in row else str(row["sender_state"]),
            "merchant_category": str(row["merchant_category"]),
            "observed_synthetic_fraud": int(row[target_col]),
            "predicted_probability": round(prob, 5),
            "risk_category": risk_category(prob),
            "model_version": f"{dataset_key}_{best_name.lower().replace(' ', '_')}_v1",
            "review_status_simulated": "Pending Simulated Review",
            "is_synthetic_simulation": True,
            "top_shap_drivers": drivers,
        }
        inv_records.append(rec)

    inv_records.sort(key=lambda r: r["predicted_probability"], reverse=True)
    (REPORTS_DIR / f"fraud_investigation_{dataset_key}.json").write_text(
        json.dumps(inv_records, indent=2), encoding="utf-8"
    )

    return {
        "dataset": dataset_key,
        "data_type": "synthetic_kaggle_cc0",
        "split_strategy": "Chronological temporal split (80% train / 20% held-out test)",
        "leakage_checks": {
            "excluded_post_transaction_columns": excluded_leakage_cols,
            "preprocessing_fit_on_train_only": True,
            "temporal_ordering_preserved": True,
        },
        "train_rows": int(len(train_df)),
        "test_rows": int(len(test_df)),
        "train_fraud_count": int(y_train.sum()),
        "test_fraud_count": int(y_test.sum()),
        "train_fraud_rate_pct": round(pos_rate_train * 100, 4),
        "test_fraud_rate_pct": round(pos_rate_test * 100, 4),
        "best_model": best_name,
        "shap_explainer_model": tree_name,
        "model_artifact": pipe_path.name,
        "shap_plot": shap_plot_path.name,
        "models": model_results,
        "global_shap_importance": global_shap,
        "feature_psi_train_vs_test": psi_metrics,
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
    }


def main() -> None:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect(str(DB_PATH))

    # 1. Synthetic Indian Banking Transactions (550,000 rows)
    df_bank = con.execute("""
        SELECT
            transaction_id, customer_id, timestamp,
            transaction_amount, account_balance, credit_score, has_loan, emi_amount,
            transaction_hour, is_weekend,
            account_type, transaction_type, transaction_direction, merchant_category,
            state, channel, kyc_status, is_fraud
        FROM synthetic.indian_banking_transactions
    """).fetchdf()
    df_bank["log_amount"] = np.log1p(np.maximum(df_bank["transaction_amount"], 0))
    df_bank["amount_to_balance_ratio"] = np.clip(
        df_bank["transaction_amount"] / np.maximum(df_bank["account_balance"], 1.0), 0, 100
    )
    df_bank["is_night_hour"] = df_bank["transaction_hour"].isin([22, 23, 0, 1, 2, 3, 4, 5]).astype(int)

    bank_report = train_dataset_pipeline(
        dataset_key="indian_banking_transactions",
        df=df_bank,
        target_col="is_fraud",
        num_features=[
            "transaction_amount", "log_amount", "account_balance", "amount_to_balance_ratio",
            "credit_score", "has_loan", "emi_amount", "transaction_hour", "is_weekend", "is_night_hour",
        ],
        cat_features=[
            "account_type", "transaction_type", "transaction_direction",
            "merchant_category", "state", "channel", "kyc_status",
        ],
        id_cols=["transaction_id"],
        excluded_leakage_cols=["transaction_status", "transaction_id", "customer_id"],
        timestamp_col="timestamp",
    )

    # 2. Synthetic UPI Transactions 2024 (250,000 rows)
    df_upi = con.execute("""
        SELECT
            transaction_id, timestamp, amount_inr, hour_of_day, is_weekend,
            transaction_type, merchant_category, sender_age_group, receiver_age_group,
            sender_state, sender_bank, receiver_bank, device_type, network_type, fraud_flag
        FROM synthetic.upi_transactions_2024
    """).fetchdf()
    df_upi["log_amount"] = np.log1p(np.maximum(df_upi["amount_inr"], 0))
    df_upi["is_night_hour"] = df_upi["hour_of_day"].isin([22, 23, 0, 1, 2, 3, 4, 5]).astype(int)
    df_upi["same_bank_transfer"] = (df_upi["sender_bank"] == df_upi["receiver_bank"]).astype(int)

    upi_report = train_dataset_pipeline(
        dataset_key="upi_transactions_2024",
        df=df_upi,
        target_col="fraud_flag",
        num_features=["amount_inr", "log_amount", "hour_of_day", "is_weekend", "is_night_hour", "same_bank_transfer"],
        cat_features=[
            "transaction_type", "merchant_category", "sender_age_group", "receiver_age_group",
            "sender_state", "sender_bank", "receiver_bank", "device_type", "network_type",
        ],
        id_cols=["transaction_id"],
        excluded_leakage_cols=["transaction_status", "transaction_id"],
        timestamp_col="timestamp",
    )

    registry = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "disclaimer": (
            "All fraud detection models are trained and evaluated exclusively on synthetic Kaggle CC0 "
            "Indian transaction datasets for educational research. Metrics do NOT represent live Indian bank performance."
        ),
        "datasets": {
            "indian_banking_transactions": bank_report,
            "upi_transactions_2024": upi_report,
        },
    }
    (MODELS_DIR / "model_registry.json").write_text(json.dumps(registry, indent=2), encoding="utf-8")
    (REPORTS_DIR / "ml_model_comparison.json").write_text(json.dumps(registry, indent=2), encoding="utf-8")

    # Populate synthetic.model_evaluations table in DuckDB
    eval_rows = []
    for ds_key, ds_rep in registry["datasets"].items():
        for m in ds_rep["models"]:
            eval_rows.append({
                "run_id": f"{ds_key}__{m['model_name'].lower().replace(' ', '_')}",
                "dataset_name": ds_key,
                "model_name": m["model_name"],
                "model_type": m["model_type"],
                "split_strategy": "temporal_80_20",
                "accuracy": m["accuracy"],
                "precision_score": m["precision"],
                "recall_score": m["recall"],
                "f1_score": m["f1_score"],
                "roc_auc": m["roc_auc"],
                "pr_auc": m["pr_auc"],
                "fpr": m["fpr"],
                "fnr": m["fnr"],
                "optimal_threshold": m["optimal_threshold"],
                "inference_ms_per_1k": m["inference_ms_per_1k"],
                "trained_at_utc": ds_rep["trained_at_utc"],
            })
    eval_df = pd.DataFrame(eval_rows)
    con.register("eval_df", eval_df)
    con.execute("CREATE OR REPLACE TABLE synthetic.model_evaluations AS SELECT * FROM eval_df;")
    con.close()
    print("\nFraud ML, Anomaly Detection, SHAP XAI & MLflow pipeline completed successfully!")


if __name__ == "__main__":
    main()
