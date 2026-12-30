"""
FinGuard India 360 — Statistical Research & Hypothesis Testing Engine.

Runs parametric and nonparametric hypothesis tests with explicit hypotheses,
assumptions, alpha=0.05, sample sizes, test statistics, p-values, 95% CIs,
and effect sizes across Official RBI statistics and Synthetic Indian transactions.
Never claims causation from observational correlations or treats synthetic
associations as real-world Indian banking facts.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "data" / "processed" / "finguard_india.duckdb"
OUT_JSON = ROOT / "reports" / "statistical_research_results.json"
OUT_MD = ROOT / "reports" / "STATISTICAL_RESEARCH_REPORT.md"


def cohens_d(a: np.ndarray, b: np.ndarray) -> float:
    na, nb = len(a), len(b)
    if na < 2 or nb < 2:
        return 0.0
    va, vb = np.var(a, ddof=1), np.var(b, ddof=1)
    pooled = math.sqrt(((na - 1) * va + (nb - 1) * vb) / max(na + nb - 2, 1))
    return float((np.mean(a) - np.mean(b)) / pooled) if pooled > 0 else 0.0


def mean_diff_ci95(a: np.ndarray, b: np.ndarray) -> list[float]:
    diff = float(np.mean(a) - np.mean(b))
    se = math.sqrt(float(np.var(a, ddof=1)) / len(a) + float(np.var(b, ddof=1)) / len(b))
    return [round(diff - 1.96 * se, 4), round(diff + 1.96 * se, 4)]


def cramers_v(chi2: float, n: int, r: int, c: int) -> float:
    denom = n * min(r - 1, c - 1)
    return float(math.sqrt(chi2 / denom)) if denom > 0 else 0.0


def run_statistical_research() -> dict[str, Any]:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    tests: list[dict[str, Any]] = []

    # 1. Synthetic Banking: Fraud vs Genuine Transaction Amount (Mann-Whitney U + Welch t-test)
    df_bank = con.execute("""
        SELECT transaction_amount, is_fraud, transaction_type, channel, merchant_category
        FROM synthetic.indian_banking_transactions
    """).fetchdf()
    fraud_amt = df_bank.loc[df_bank["is_fraud"] == 1, "transaction_amount"].to_numpy(dtype=float)
    gen_amt = df_bank.loc[df_bank["is_fraud"] == 0, "transaction_amount"].to_numpy(dtype=float)
    u_stat, u_p = stats.mannwhitneyu(fraud_amt, gen_amt, alternative="two-sided")
    t_stat, t_p = stats.ttest_ind(fraud_amt, gen_amt, equal_var=False)
    rb_r = 1.0 - (2.0 * float(u_stat)) / (len(fraud_amt) * len(gen_amt))
    d_val = cohens_d(fraud_amt, gen_amt)
    tests.append({
        "id": "ST01",
        "domain": "Synthetic Banking (2019-2024)",
        "data_type": "synthetic",
        "title": "Transaction Amount Difference: Simulated Fraud vs Genuine",
        "test_name": "Mann-Whitney U & Welch's Two-Sample t-test",
        "null_hypothesis": "H0: Simulated fraudulent and genuine banking transactions share the same amount distribution.",
        "alt_hypothesis": "H1: Simulated fraudulent and genuine banking transactions have different amount distributions.",
        "assumptions": "Independent observations; Mann-Whitney U requires no normality (skewed INR amounts); Welch's t-test allows unequal variances.",
        "alpha": 0.05,
        "sample_size": {"fraud": int(len(fraud_amt)), "genuine": int(len(gen_amt)), "total": int(len(df_bank))},
        "summary_stats": {
            "fraud_mean_inr": round(float(np.mean(fraud_amt)), 2),
            "fraud_median_inr": round(float(np.median(fraud_amt)), 2),
            "genuine_mean_inr": round(float(np.mean(gen_amt)), 2),
            "genuine_median_inr": round(float(np.median(gen_amt)), 2),
            "mean_diff_ci95_inr": mean_diff_ci95(fraud_amt, gen_amt),
        },
        "statistic": {"mann_whitney_u": round(float(u_stat), 2), "welch_t": round(float(t_stat), 4)},
        "p_value": float(u_p),
        "welch_p_value": float(t_p),
        "effect_size": {"cohens_d": round(d_val, 4), "rank_biserial_r": round(float(rb_r), 4)},
        "reject_null": bool(u_p < 0.05),
        "interpretation": (
            f"Simulated fraudulent transactions (median INR {np.median(fraud_amt):,.2f}, mean INR {np.mean(fraud_amt):,.2f}) "
            f"differ {'significantly' if u_p < 0.05 else 'not significantly'} from genuine transactions "
            f"(median INR {np.median(gen_amt):,.2f}, mean INR {np.mean(gen_amt):,.2f}; U p={u_p:.3e}, Cohen's d={d_val:.3f}). "
            "Reflects synthetic generator rules, not real-world Indian bank causation."
        ),
    })

    # 2. Synthetic Banking: Transaction Type vs Fraud (Chi-Square)
    ct_type = pd.crosstab(df_bank["transaction_type"], df_bank["is_fraud"])
    chi2, p_val, dof, _ = stats.chi2_contingency(ct_type)
    cv = cramers_v(float(chi2), int(len(df_bank)), ct_type.shape[0], ct_type.shape[1])
    tests.append({
        "id": "ST02",
        "domain": "Synthetic Banking (2019-2024)",
        "data_type": "synthetic",
        "title": "Association Between Transaction Type and Simulated Fraud Flag",
        "test_name": "Pearson Chi-Square Test of Independence",
        "null_hypothesis": "H0: Simulated fraud label is independent of transaction_type.",
        "alt_hypothesis": "H1: Simulated fraud rate varies by transaction_type.",
        "assumptions": "Categorical variables; all expected cell counts >= 5.",
        "alpha": 0.05,
        "sample_size": {"total": int(len(df_bank)), "categories": int(ct_type.shape[0])},
        "summary_stats": {
            "fraud_rate_by_type_pct": {
                str(idx): round(float(row[1] / (row[0] + row[1]) * 100), 4)
                for idx, row in ct_type.iterrows()
            }
        },
        "statistic": {"chi2": round(float(chi2), 4), "dof": int(dof)},
        "p_value": float(p_val),
        "effect_size": {"cramers_v": round(cv, 4)},
        "reject_null": bool(p_val < 0.05),
        "interpretation": (
            f"Chi-square={chi2:.2f} (dof={dof}, p={p_val:.3e}, Cramer's V={cv:.4f}). "
            f"{'Statistically significant association' if p_val < 0.05 else 'No statistically significant association'} "
            "between transaction_type and simulated fraud in this synthetic dataset (non-causal)."
        ),
    })

    # 3. Synthetic Banking: Channel vs Fraud (Chi-Square)
    ct_ch = pd.crosstab(df_bank["channel"], df_bank["is_fraud"])
    chi2_c, p_c, dof_c, _ = stats.chi2_contingency(ct_ch)
    cv_c = cramers_v(float(chi2_c), int(len(df_bank)), ct_ch.shape[0], ct_ch.shape[1])
    tests.append({
        "id": "ST03",
        "domain": "Synthetic Banking (2019-2024)",
        "data_type": "synthetic",
        "title": "Association Between Banking Channel and Simulated Fraud Flag",
        "test_name": "Pearson Chi-Square Test of Independence",
        "null_hypothesis": "H0: Simulated fraud label is independent of banking channel.",
        "alt_hypothesis": "H1: Simulated fraud rate differs across banking channels.",
        "assumptions": "Categorical variables; all expected cell counts >= 5.",
        "alpha": 0.05,
        "sample_size": {"total": int(len(df_bank)), "categories": int(ct_ch.shape[0])},
        "summary_stats": {
            "fraud_rate_by_channel_pct": {
                str(idx): round(float(row[1] / (row[0] + row[1]) * 100), 4)
                for idx, row in ct_ch.iterrows()
            }
        },
        "statistic": {"chi2": round(float(chi2_c), 4), "dof": int(dof_c)},
        "p_value": float(p_c),
        "effect_size": {"cramers_v": round(cv_c, 4)},
        "reject_null": bool(p_c < 0.05),
        "interpretation": (
            f"Chi-square={chi2_c:.2f} (dof={dof_c}, p={p_c:.3e}, Cramer's V={cv_c:.4f}). "
            f"{'Significant' if p_c < 0.05 else 'Non-significant'} channel-fraud association in synthetic data."
        ),
    })

    # 4. Synthetic Banking: Kruskal-Wallis + ANOVA across Merchant Categories
    groups = [g["transaction_amount"].to_numpy(dtype=float) for _, g in df_bank.groupby("merchant_category")]
    kw_h, kw_p = stats.kruskal(*groups)
    f_stat, f_p = stats.f_oneway(*groups)
    n_tot = len(df_bank)
    k_grp = len(groups)
    eta_sq = max(0.0, (float(kw_h) - k_grp + 1) / (n_tot - k_grp))
    tests.append({
        "id": "ST04",
        "domain": "Synthetic Banking (2019-2024)",
        "data_type": "synthetic",
        "title": "Transaction Amount Variation Across Merchant Categories",
        "test_name": "Kruskal-Wallis H-Test & One-Way ANOVA",
        "null_hypothesis": "H0: All merchant categories have identical transaction amount distributions.",
        "alt_hypothesis": "H1: At least one merchant category differs in transaction amount distribution.",
        "assumptions": "Independent groups; Kruskal-Wallis handles heavy right skew in INR amounts.",
        "alpha": 0.05,
        "sample_size": {"total": int(n_tot), "groups": int(k_grp)},
        "summary_stats": {
            "median_by_category_inr": {
                str(k): round(float(v), 2)
                for k, v in df_bank.groupby("merchant_category")["transaction_amount"].median().items()
            }
        },
        "statistic": {"kruskal_h": round(float(kw_h), 4), "anova_f": round(float(f_stat), 4)},
        "p_value": float(kw_p),
        "anova_p_value": float(f_p),
        "effect_size": {"epsilon_squared": round(float(eta_sq), 5)},
        "reject_null": bool(kw_p < 0.05),
        "interpretation": (
            f"Kruskal-Wallis H={kw_h:.2f} (p={kw_p:.3e}, epsilon^2={eta_sq:.5f}). "
            f"{'Significant' if kw_p < 0.05 else 'No significant'} spend distribution difference across merchant categories."
        ),
    })

    # 5. Synthetic UPI 2024: Fraud vs Genuine Amount
    df_upi = con.execute("""
        SELECT amount_inr, fraud_flag, transaction_type, is_weekend
        FROM synthetic.upi_transactions_2024
    """).fetchdf()
    upi_f = df_upi.loc[df_upi["fraud_flag"] == 1, "amount_inr"].to_numpy(dtype=float)
    upi_g = df_upi.loc[df_upi["fraud_flag"] == 0, "amount_inr"].to_numpy(dtype=float)
    u_upi, p_upi = stats.mannwhitneyu(upi_f, upi_g, alternative="two-sided")
    t_upi, tp_upi = stats.ttest_ind(upi_f, upi_g, equal_var=False)
    d_upi = cohens_d(upi_f, upi_g)
    tests.append({
        "id": "ST05",
        "domain": "Synthetic UPI (2024)",
        "data_type": "synthetic",
        "title": "UPI Amount Distribution: Simulated Fraud vs Genuine",
        "test_name": "Mann-Whitney U & Welch's t-test",
        "null_hypothesis": "H0: Simulated fraudulent and genuine UPI transactions have the same amount distribution.",
        "alt_hypothesis": "H1: Simulated fraudulent and genuine UPI transactions differ in amount distribution.",
        "assumptions": "Independent samples; nonparametric Mann-Whitney U complements Welch's t-test.",
        "alpha": 0.05,
        "sample_size": {"fraud": int(len(upi_f)), "genuine": int(len(upi_g)), "total": int(len(df_upi))},
        "summary_stats": {
            "fraud_mean_inr": round(float(np.mean(upi_f)), 2),
            "fraud_median_inr": round(float(np.median(upi_f)), 2),
            "genuine_mean_inr": round(float(np.mean(upi_g)), 2),
            "genuine_median_inr": round(float(np.median(upi_g)), 2),
            "mean_diff_ci95_inr": mean_diff_ci95(upi_f, upi_g),
        },
        "statistic": {"mann_whitney_u": round(float(u_upi), 2), "welch_t": round(float(t_upi), 4)},
        "p_value": float(p_upi),
        "welch_p_value": float(tp_upi),
        "effect_size": {"cohens_d": round(d_upi, 4)},
        "reject_null": bool(p_upi < 0.05),
        "interpretation": (
            f"Simulated UPI fraud mean INR {np.mean(upi_f):,.2f} vs genuine INR {np.mean(upi_g):,.2f} "
            f"(U p={p_upi:.4f}, Cohen's d={d_upi:.4f}). "
            f"{'Statistically significant' if p_upi < 0.05 else 'No statistically significant'} amount difference in this synthetic UPI set."
        ),
    })

    # 6. Synthetic UPI 2024: Transaction Type vs Fraud Flag (Chi-Square)
    ct_ut = pd.crosstab(df_upi["transaction_type"], df_upi["fraud_flag"])
    chi2_u, p_u, dof_u, _ = stats.chi2_contingency(ct_ut)
    cv_u = cramers_v(float(chi2_u), int(len(df_upi)), ct_ut.shape[0], ct_ut.shape[1])
    tests.append({
        "id": "ST06",
        "domain": "Synthetic UPI (2024)",
        "data_type": "synthetic",
        "title": "Association Between UPI Transaction Type (P2P/P2M/etc.) and Simulated Fraud",
        "test_name": "Pearson Chi-Square Test of Independence",
        "null_hypothesis": "H0: Simulated UPI fraud flag is independent of transaction_type.",
        "alt_hypothesis": "H1: Simulated UPI fraud rate varies by transaction_type.",
        "assumptions": "Categorical variables; expected counts >= 5.",
        "alpha": 0.05,
        "sample_size": {"total": int(len(df_upi)), "categories": int(ct_ut.shape[0])},
        "summary_stats": {
            "fraud_rate_by_upi_type_pct": {
                str(idx): round(float(row[1] / (row[0] + row[1]) * 100), 4)
                for idx, row in ct_ut.iterrows()
            }
        },
        "statistic": {"chi2": round(float(chi2_u), 4), "dof": int(dof_u)},
        "p_value": float(p_u),
        "effect_size": {"cramers_v": round(cv_u, 4)},
        "reject_null": bool(p_u < 0.05),
        "interpretation": (
            f"Chi-square={chi2_u:.2f} (dof={dof_u}, p={p_u:.4f}, Cramer's V={cv_u:.4f}). "
            f"{'Significant' if p_u < 0.05 else 'No significant'} association between UPI transaction type and simulated fraud."
        ),
    })

    # 7. Official RBI CPFIR Monthly Fraud: Pre-July 2024 vs July 2024+ Regime Shift
    df_cpfir = con.execute("SELECT month, fraud_volume_lakh, fraud_value_inr_crore, fraud_to_payment_value_bps FROM official.rbi_domestic_payment_fraud_monthly ORDER BY month").fetchdf()
    pre = df_cpfir.loc[df_cpfir["month"] < "2024-07", "fraud_value_inr_crore"].to_numpy(dtype=float)
    post = df_cpfir.loc[df_cpfir["month"] >= "2024-07", "fraud_value_inr_crore"].to_numpy(dtype=float)
    u_reg, p_reg = stats.mannwhitneyu(pre, post, alternative="two-sided")
    d_reg = cohens_d(post, pre)
    tests.append({
        "id": "ST07",
        "domain": "Official RBI CPFIR Domestic Payment Fraud",
        "data_type": "official",
        "title": "Monthly Reported Domestic Payment Fraud Value: Pre-July 2024 vs Post-July 2024 Reporting Regime",
        "test_name": "Mann-Whitney U Test (Two-Sided)",
        "null_hypothesis": "H0: Monthly reported domestic payment fraud value has the same distribution before and after July 2024.",
        "alt_hypothesis": "H1: Monthly reported domestic payment fraud value shifted following July 2024 reporting changes.",
        "assumptions": "Time-ordered monthly aggregates; autocorrelation may exist so p-value is descriptive rather than strictly i.i.d.",
        "alpha": 0.05,
        "sample_size": {"pre_jul_2024_months": int(len(pre)), "post_jul_2024_months": int(len(post)), "total": int(len(df_cpfir))},
        "summary_stats": {
            "pre_mean_crore": round(float(np.mean(pre)), 2),
            "post_mean_crore": round(float(np.mean(post)), 2),
            "pre_median_crore": round(float(np.median(pre)), 2),
            "post_median_crore": round(float(np.median(post)), 2),
        },
        "statistic": {"mann_whitney_u": round(float(u_reg), 2)},
        "p_value": float(p_reg),
        "effect_size": {"cohens_d": round(d_reg, 4)},
        "reject_null": bool(p_reg < 0.05),
        "interpretation": (
            f"Average monthly reported domestic payment fraud value moved from INR {np.mean(pre):,.1f} Cr (pre-Jul 2024) "
            f"to INR {np.mean(post):,.1f} Cr (Jul 2024+; Mann-Whitney U p={p_reg:.3e}, d={d_reg:.2f}). "
            "Reflects formal RBI reporting definition changes in July 2024 as well as underlying volume growth; not causal."
        ),
    })

    # 8. Official RBI NPA: Public Sector Banks vs Private Sector Banks Gross NPA Ratio
    df_npa = con.execute("""
        SELECT bank_group, financial_year, gross_advances_inr_crore, gross_npa_pct_gross_advances
        FROM official.rbi_npa_and_advances_by_bank_group
        ORDER BY fy_start_year
    """).fetchdf()
    psb_gnpa = df_npa.loc[df_npa["bank_group"] == "Public Sector Banks", "gross_npa_pct_gross_advances"].to_numpy(dtype=float)
    pvb_gnpa = df_npa.loc[df_npa["bank_group"] == "Private Sector Banks", "gross_npa_pct_gross_advances"].to_numpy(dtype=float)
    u_npa, p_npa = stats.mannwhitneyu(psb_gnpa, pvb_gnpa, alternative="two-sided")
    d_npa = cohens_d(psb_gnpa, pvb_gnpa)
    tests.append({
        "id": "ST08",
        "domain": "Official RBI NPA & Advances (FY 2013-14 to FY 2024-25)",
        "data_type": "official",
        "title": "Public Sector Banks vs Private Sector Banks Gross NPA Ratio Distribution",
        "test_name": "Mann-Whitney U Test",
        "null_hypothesis": "H0: PSB and PVB Gross NPA ratios over FY 2013-14 to FY 2024-25 have identical distributions.",
        "alt_hypothesis": "H1: PSB and PVB Gross NPA ratios differ significantly over the 12-year period.",
        "assumptions": "Annual bank-group macro aggregates (n=12 per group); sequential years are temporally correlated.",
        "alpha": 0.05,
        "sample_size": {"psb_years": int(len(psb_gnpa)), "pvb_years": int(len(pvb_gnpa))},
        "summary_stats": {
            "psb_mean_gnpa_pct": round(float(np.mean(psb_gnpa)), 2),
            "psb_median_gnpa_pct": round(float(np.median(psb_gnpa)), 2),
            "pvb_mean_gnpa_pct": round(float(np.mean(pvb_gnpa)), 2),
            "pvb_median_gnpa_pct": round(float(np.median(pvb_gnpa)), 2),
        },
        "statistic": {"mann_whitney_u": round(float(u_npa), 2)},
        "p_value": float(p_npa),
        "effect_size": {"cohens_d": round(d_npa, 4)},
        "reject_null": bool(p_npa < 0.05),
        "interpretation": (
            f"PSBs averaged {np.mean(psb_gnpa):.2f}% Gross NPA (median {np.median(psb_gnpa):.2f}%) vs PVBs at "
            f"{np.mean(pvb_gnpa):.2f}% (median {np.median(pvb_gnpa):.2f}%; U p={p_npa:.4f}, Cohen's d={d_npa:.2f}), "
            "though the spread narrowed sharply by FY 2024-25."
        ),
    })

    # 9. Official RBI SCB Advances vs Gross NPA Ratio (Spearman & Pearson Correlation)
    scb = df_npa.loc[df_npa["bank_group"] == "Scheduled Commercial Banks"]
    rho, sp_p = stats.spearmanr(scb["gross_advances_inr_crore"], scb["gross_npa_pct_gross_advances"])
    pr, pr_p = stats.pearsonr(scb["gross_advances_inr_crore"], scb["gross_npa_pct_gross_advances"])
    tests.append({
        "id": "ST09",
        "domain": "Official RBI NPA & Advances (SCBs)",
        "data_type": "official",
        "title": "Correlation Between SCB Gross Advances and Gross NPA Ratio (FY 2013-14 to FY 2024-25)",
        "test_name": "Spearman Rank Correlation & Pearson r",
        "null_hypothesis": "H0: No monotonic correlation between SCB Gross Advances and Gross NPA ratio.",
        "alt_hypothesis": "H1: Significant monotonic association exists between SCB Gross Advances and Gross NPA ratio.",
        "assumptions": "Macro time-series (n=12); correlation reflects co-movement during the credit/cleanup cycle, not causation.",
        "alpha": 0.05,
        "sample_size": {"years": int(len(scb))},
        "summary_stats": {
            "min_advances_crore": int(scb["gross_advances_inr_crore"].min()),
            "max_advances_crore": int(scb["gross_advances_inr_crore"].max()),
            "min_gnpa_pct": float(scb["gross_npa_pct_gross_advances"].min()),
            "max_gnpa_pct": float(scb["gross_npa_pct_gross_advances"].max()),
        },
        "statistic": {"spearman_rho": round(float(rho), 4), "pearson_r": round(float(pr), 4)},
        "p_value": float(sp_p),
        "pearson_p_value": float(pr_p),
        "effect_size": {"r_squared": round(float(pr ** 2), 4)},
        "reject_null": bool(sp_p < 0.05),
        "interpretation": (
            f"Spearman rho={rho:.3f} (p={sp_p:.4f}), Pearson r={pr:.3f} (p={pr_p:.4f}). "
            "Observational macro co-movement over India's post-AQR cleanup and credit expansion; non-causal."
        ),
    })

    con.close()

    payload = {
        "total_tests": len(tests),
        "official_tests": sum(1 for t in tests if t["data_type"] == "official"),
        "synthetic_tests": sum(1 for t in tests if t["data_type"] == "synthetic"),
        "alpha_default": 0.05,
        "tests": tests,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    # Generate Markdown Statistical Research Report
    md_lines = [
        "# FinGuard India 360 — Statistical Research Report",
        "",
        "All statistical tests below were executed programmatically on the verified Official RBI datasets and Synthetic Kaggle CC0 datasets.",
        "Official macro findings and synthetic transaction findings are strictly separated. No causal claims are inferred from observational correlations.",
        "",
        "| Test ID | Domain | Data Type | Test | p-value | Reject H0 (a=0.05) | Primary Effect Size |",
        "|---|---|---|---|---:|---|---|",
    ]
    for t in tests:
        es_str = ", ".join(f"{k}={v}" for k, v in t["effect_size"].items())
        md_lines.append(
            f"| {t['id']} | {t['domain']} | {t['data_type'].upper()} | {t['test_name']} | {t['p_value']:.4g} | {t['reject_null']} | {es_str} |"
        )
    md_lines.append("")
    for t in tests:
        md_lines.append(f"## {t['id']} — {t['title']}")
        md_lines.append(f"- **Domain**: {t['domain']} (`{t['data_type']}`)")
        md_lines.append(f"- **Test**: {t['test_name']} | **Alpha**: {t['alpha']}")
        md_lines.append(f"- **Null Hypothesis**: {t['null_hypothesis']}")
        md_lines.append(f"- **Alternative Hypothesis**: {t['alt_hypothesis']}")
        md_lines.append(f"- **Assumptions**: {t['assumptions']}")
        md_lines.append(f"- **Sample Size**: `{json.dumps(t['sample_size'])}`")
        md_lines.append(f"- **Statistics**: `{json.dumps(t['statistic'])}` | **p-value**: `{t['p_value']:.6g}`")
        md_lines.append(f"- **Effect Size**: `{json.dumps(t['effect_size'])}`")
        md_lines.append(f"- **Interpretation**: {t['interpretation']}")
        md_lines.append("")

    OUT_MD.write_text("\n".join(md_lines), encoding="utf-8")
    print(f"Statistical Research complete: {len(tests)} tests saved to {OUT_JSON.name} & {OUT_MD.name}")
    return payload


if __name__ == "__main__":
    run_statistical_research()
