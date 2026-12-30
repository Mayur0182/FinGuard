"""
FinGuard India 360 — Customer Segmentation Intelligence (Synthetic Banking Customers).

Uses derived `synthetic.customer_profiles` (79,916 unique simulated customers from
`indian_banking_transactions`). Runs StandardScaler, Elbow analysis (K=2..8),
Silhouette analysis, K-Means clustering, Hierarchical (Ward) comparison, and 2D PCA.
Labels clusters with neutral descriptive names derived strictly from measured centroids.
Never fabricates CLV, customer profitability, or individual borrower default outcomes.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "data" / "processed" / "finguard_india.duckdb"
OUT_JSON = ROOT / "reports" / "customer_segmentation_results.json"
OUT_CSV = ROOT / "data" / "exports" / "customer_segments_summary.csv"


def assign_neutral_label(row: dict[str, Any], overall_spend: float, overall_bal: float) -> str:
    loan_tag = "Loan-Active" if row["loan_penetration_pct"] >= 50 else "Non-Loan"
    spend_tag = "High-Spend" if row["avg_total_spend_inr"] >= overall_spend * 1.15 else (
        "Low-Spend" if row["avg_total_spend_inr"] <= overall_spend * 0.85 else "Mid-Spend"
    )
    bal_tag = "High-Balance" if row["avg_balance_inr"] >= overall_bal * 1.10 else "Standard-Balance"
    return f"{spend_tag} {loan_tag} ({bal_tag})"


def run_segmentation() -> dict[str, Any]:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    df = con.execute("SELECT * FROM synthetic.customer_profiles").fetchdf()
    con.close()

    feat_df = pd.DataFrame({
        "txn_count": df["txn_count"].astype(float),
        "log_total_spend": np.log1p(np.maximum(df["total_spend_inr"].astype(float), 0)),
        "log_avg_spend": np.log1p(np.maximum(df["avg_spend_inr"].astype(float), 0)),
        "log_avg_balance": np.log1p(np.maximum(df["avg_account_balance_inr"].astype(float), 0)),
        "avg_credit_score": df["avg_credit_score"].astype(float),
        "has_loan": df["has_loan"].astype(float),
        "log_avg_emi": np.log1p(np.maximum(df["avg_emi_inr"].astype(float), 0)),
        "weekend_txn_pct": df["weekend_txn_pct"].fillna(0).astype(float),
    })

    scaler = StandardScaler()
    X = scaler.fit_transform(feat_df)

    rng = np.random.RandomState(42)
    sil_idx = rng.choice(len(X), size=min(8000, len(X)), replace=False)
    X_sil = X[sil_idx]

    elbow_silhouette: list[dict[str, Any]] = []
    for k in range(2, 9):
        km = KMeans(n_clusters=k, n_init=10, random_state=42)
        labels_k = km.fit_predict(X)
        sil = float(silhouette_score(X_sil, labels_k[sil_idx]))
        elbow_silhouette.append({
            "k": k,
            "inertia": round(float(km.inertia_), 2),
            "silhouette_score": round(sil, 4),
        })

    # Choose K=4 for clean interpretable banking segments (or highest silhouette in 3..6)
    best_k_entry = max([e for e in elbow_silhouette if 3 <= e["k"] <= 6], key=lambda e: e["silhouette_score"])
    chosen_k = int(best_k_entry["k"])

    km_final = KMeans(n_clusters=chosen_k, n_init=15, random_state=42)
    df["cluster_id"] = km_final.fit_predict(X)

    # Hierarchical clustering (Ward) comparison on 4,000-customer sample
    hier_idx = rng.choice(len(X), size=min(4000, len(X)), replace=False)
    hier = AgglomerativeClustering(n_clusters=chosen_k, linkage="ward")
    hier_labels = hier.fit_predict(X[hier_idx])
    hier_sil = float(silhouette_score(X[hier_idx], hier_labels))

    # PCA 2D projection
    pca = PCA(n_components=2, random_state=42)
    coords = pca.fit_transform(X)
    df["pca_1"] = coords[:, 0]
    df["pca_2"] = coords[:, 1]

    overall_spend = float(df["total_spend_inr"].mean())
    overall_bal = float(df["avg_account_balance_inr"].mean())

    segment_profiles: list[dict[str, Any]] = []
    for cid, grp in df.groupby("cluster_id"):
        prof = {
            "cluster_id": int(cid),
            "customer_count": int(len(grp)),
            "customer_share_pct": round(len(grp) * 100.0 / len(df), 2),
            "avg_txn_count": round(float(grp["txn_count"].mean()), 2),
            "avg_total_spend_inr": round(float(grp["total_spend_inr"].mean()), 2),
            "avg_txn_spend_inr": round(float(grp["avg_spend_inr"].mean()), 2),
            "avg_balance_inr": round(float(grp["avg_account_balance_inr"].mean()), 2),
            "avg_credit_score": round(float(grp["avg_credit_score"].mean()), 1),
            "loan_penetration_pct": round(float(grp["has_loan"].mean() * 100.0), 2),
            "avg_emi_inr": round(float(grp["avg_emi_inr"].mean()), 2),
            "weekend_txn_pct": round(float(grp["weekend_txn_pct"].mean()), 2),
            "synthetic_fraud_rate_pct": round(float(grp["synthetic_fraud_rate_pct"].mean()), 4),
            "top_payment_method": str(grp["preferred_payment_method"].mode().iloc[0]),
            "top_merchant_category": str(grp["preferred_merchant_category"].mode().iloc[0]),
            "top_account_type": str(grp["primary_account_type"].mode().iloc[0]),
            "top_state": str(grp["primary_state"].mode().iloc[0]),
        }
        prof["segment_label"] = assign_neutral_label(prof, overall_spend, overall_bal)
        segment_profiles.append(prof)

    label_map = {p["cluster_id"]: p["segment_label"] for p in segment_profiles}

    # Sample 600 points for interactive PCA scatter plot
    scatter_idx = rng.choice(len(df), size=min(600, len(df)), replace=False)
    pca_points = [
        {
            "customer_id": str(df.iloc[i]["customer_id"]),
            "cluster_id": int(df.iloc[i]["cluster_id"]),
            "segment_label": label_map[int(df.iloc[i]["cluster_id"])],
            "pca_1": round(float(df.iloc[i]["pca_1"]), 3),
            "pca_2": round(float(df.iloc[i]["pca_2"]), 3),
            "total_spend_inr": round(float(df.iloc[i]["total_spend_inr"]), 2),
            "avg_credit_score": round(float(df.iloc[i]["avg_credit_score"]), 1),
        }
        for i in scatter_idx
    ]

    result = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "data_type": "synthetic_kaggle_cc0",
        "disclaimer": (
            "Derived from simulated customer_id records in synthetic indian_banking_transactions. "
            "Neutral descriptive segments only; no fabricated CLV, profitability, or individual default outcomes."
        ),
        "total_customers": int(len(df)),
        "features_used": list(feat_df.columns),
        "chosen_k": chosen_k,
        "kmeans_silhouette_score": best_k_entry["silhouette_score"],
        "hierarchical_ward_silhouette_sample": round(hier_sil, 4),
        "pca_explained_variance_ratio": [round(float(v), 4) for v in pca.explained_variance_ratio_],
        "elbow_silhouette_curve": elbow_silhouette,
        "segments": segment_profiles,
        "pca_scatter_sample": pca_points,
    }

    OUT_JSON.write_text(json.dumps(result, indent=2), encoding="utf-8")
    pd.DataFrame(segment_profiles).to_csv(OUT_CSV, index=False)
    print(f"Customer Segmentation complete: {len(df):,} customers -> {chosen_k} segments (Silhouette={best_k_entry['silhouette_score']:.4f}, Ward={hier_sil:.4f})")
    return result


if __name__ == "__main__":
    run_segmentation()
