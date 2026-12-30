# FinGuard India 360 — Statistical Research Report

All statistical tests below were executed programmatically on the verified Official RBI datasets and Synthetic Kaggle CC0 datasets.
Official macro findings and synthetic transaction findings are strictly separated. No causal claims are inferred from observational correlations.

| Test ID | Domain | Data Type | Test | p-value | Reject H0 (a=0.05) | Primary Effect Size |
|---|---|---|---|---:|---|---|
| ST01 | Synthetic Banking (2019-2024) | SYNTHETIC | Mann-Whitney U & Welch's Two-Sample t-test | 7.538e-32 | True | cohens_d=0.6483, rank_biserial_r=-0.0976 |
| ST02 | Synthetic Banking (2019-2024) | SYNTHETIC | Pearson Chi-Square Test of Independence | 4.009e-84 | True | cramers_v=0.0275 |
| ST03 | Synthetic Banking (2019-2024) | SYNTHETIC | Pearson Chi-Square Test of Independence | 0.4383 | False | cramers_v=0.003 |
| ST04 | Synthetic Banking (2019-2024) | SYNTHETIC | Kruskal-Wallis H-Test & One-Way ANOVA | 0.04348 | True | epsilon_squared=2e-05 |
| ST05 | Synthetic UPI (2024) | SYNTHETIC | Mann-Whitney U & Welch's t-test | 0.9911 | False | cohens_d=0.1016 |
| ST06 | Synthetic UPI (2024) | SYNTHETIC | Pearson Chi-Square Test of Independence | 0.508 | False | cramers_v=0.003 |
| ST07 | Official RBI CPFIR Domestic Payment Fraud | OFFICIAL | Mann-Whitney U Test (Two-Sided) | 0.0428 | True | cohens_d=0.6694 |
| ST08 | Official RBI NPA & Advances (FY 2013-14 to FY 2024-25) | OFFICIAL | Mann-Whitney U Test | 0.003535 | True | cohens_d=1.5501 |
| ST09 | Official RBI NPA & Advances (SCBs) | OFFICIAL | Spearman Rank Correlation & Pearson r | 0.1826 | False | r_squared=0.3164 |

## ST01 — Transaction Amount Difference: Simulated Fraud vs Genuine
- **Domain**: Synthetic Banking (2019-2024) (`synthetic`)
- **Test**: Mann-Whitney U & Welch's Two-Sample t-test | **Alpha**: 0.05
- **Null Hypothesis**: H0: Simulated fraudulent and genuine banking transactions share the same amount distribution.
- **Alternative Hypothesis**: H1: Simulated fraudulent and genuine banking transactions have different amount distributions.
- **Assumptions**: Independent observations; Mann-Whitney U requires no normality (skewed INR amounts); Welch's t-test allows unequal variances.
- **Sample Size**: `{"fraud": 4873, "genuine": 545127, "total": 550000}`
- **Statistics**: `{"mann_whitney_u": 1457788853.5, "welch_t": 16.7508}` | **p-value**: `7.53772e-32`
- **Effect Size**: `{"cohens_d": 0.6483, "rank_biserial_r": -0.0976}`
- **Interpretation**: Simulated fraudulent transactions (median INR 2,691.95, mean INR 119,446.21) differ significantly from genuine transactions (median INR 2,030.99, mean INR 29,106.69; U p=7.538e-32, Cohen's d=0.648). Reflects synthetic generator rules, not real-world Indian bank causation.

## ST02 — Association Between Transaction Type and Simulated Fraud Flag
- **Domain**: Synthetic Banking (2019-2024) (`synthetic`)
- **Test**: Pearson Chi-Square Test of Independence | **Alpha**: 0.05
- **Null Hypothesis**: H0: Simulated fraud label is independent of transaction_type.
- **Alternative Hypothesis**: H1: Simulated fraud rate varies by transaction_type.
- **Assumptions**: Categorical variables; all expected cell counts >= 5.
- **Sample Size**: `{"total": 550000, "categories": 10}`
- **Statistics**: `{"chi2": 416.5554, "dof": 9}` | **p-value**: `4.00938e-84`
- **Effect Size**: `{"cramers_v": 0.0275}`
- **Interpretation**: Chi-square=416.56 (dof=9, p=4.009e-84, Cramer's V=0.0275). Statistically significant association between transaction_type and simulated fraud in this synthetic dataset (non-causal).

## ST03 — Association Between Banking Channel and Simulated Fraud Flag
- **Domain**: Synthetic Banking (2019-2024) (`synthetic`)
- **Test**: Pearson Chi-Square Test of Independence | **Alpha**: 0.05
- **Null Hypothesis**: H0: Simulated fraud label is independent of banking channel.
- **Alternative Hypothesis**: H1: Simulated fraud rate differs across banking channels.
- **Assumptions**: Categorical variables; all expected cell counts >= 5.
- **Sample Size**: `{"total": 550000, "categories": 6}`
- **Statistics**: `{"chi2": 4.8193, "dof": 5}` | **p-value**: `0.438324`
- **Effect Size**: `{"cramers_v": 0.003}`
- **Interpretation**: Chi-square=4.82 (dof=5, p=4.383e-01, Cramer's V=0.0030). Non-significant channel-fraud association in synthetic data.

## ST04 — Transaction Amount Variation Across Merchant Categories
- **Domain**: Synthetic Banking (2019-2024) (`synthetic`)
- **Test**: Kruskal-Wallis H-Test & One-Way ANOVA | **Alpha**: 0.05
- **Null Hypothesis**: H0: All merchant categories have identical transaction amount distributions.
- **Alternative Hypothesis**: H1: At least one merchant category differs in transaction amount distribution.
- **Assumptions**: Independent groups; Kruskal-Wallis handles heavy right skew in INR amounts.
- **Sample Size**: `{"total": 550000, "groups": 15}`
- **Statistics**: `{"kruskal_h": 24.1884, "anova_f": 0.7862}` | **p-value**: `0.0434777`
- **Effect Size**: `{"epsilon_squared": 2e-05}`
- **Interpretation**: Kruskal-Wallis H=24.19 (p=4.348e-02, epsilon^2=0.00002). Significant spend distribution difference across merchant categories.

## ST05 — UPI Amount Distribution: Simulated Fraud vs Genuine
- **Domain**: Synthetic UPI (2024) (`synthetic`)
- **Test**: Mann-Whitney U & Welch's t-test | **Alpha**: 0.05
- **Null Hypothesis**: H0: Simulated fraudulent and genuine UPI transactions have the same amount distribution.
- **Alternative Hypothesis**: H1: Simulated fraudulent and genuine UPI transactions differ in amount distribution.
- **Assumptions**: Independent samples; nonparametric Mann-Whitney U complements Welch's t-test.
- **Sample Size**: `{"fraud": 480, "genuine": 249520, "total": 250000}`
- **Statistics**: `{"mann_whitney_u": 59867245.5, "welch_t": 1.8354}` | **p-value**: `0.991133`
- **Effect Size**: `{"cohens_d": 0.1016}`
- **Interpretation**: Simulated UPI fraud mean INR 1,499.23 vs genuine INR 1,311.40 (U p=0.9911, Cohen's d=0.1016). No statistically significant amount difference in this synthetic UPI set.

## ST06 — Association Between UPI Transaction Type (P2P/P2M/etc.) and Simulated Fraud
- **Domain**: Synthetic UPI (2024) (`synthetic`)
- **Test**: Pearson Chi-Square Test of Independence | **Alpha**: 0.05
- **Null Hypothesis**: H0: Simulated UPI fraud flag is independent of transaction_type.
- **Alternative Hypothesis**: H1: Simulated UPI fraud rate varies by transaction_type.
- **Assumptions**: Categorical variables; expected counts >= 5.
- **Sample Size**: `{"total": 250000, "categories": 4}`
- **Statistics**: `{"chi2": 2.3238, "dof": 3}` | **p-value**: `0.507985`
- **Effect Size**: `{"cramers_v": 0.003}`
- **Interpretation**: Chi-square=2.32 (dof=3, p=0.5080, Cramer's V=0.0030). No significant association between UPI transaction type and simulated fraud.

## ST07 — Monthly Reported Domestic Payment Fraud Value: Pre-July 2024 vs Post-July 2024 Reporting Regime
- **Domain**: Official RBI CPFIR Domestic Payment Fraud (`official`)
- **Test**: Mann-Whitney U Test (Two-Sided) | **Alpha**: 0.05
- **Null Hypothesis**: H0: Monthly reported domestic payment fraud value has the same distribution before and after July 2024.
- **Alternative Hypothesis**: H1: Monthly reported domestic payment fraud value shifted following July 2024 reporting changes.
- **Assumptions**: Time-ordered monthly aggregates; autocorrelation may exist so p-value is descriptive rather than strictly i.i.d.
- **Sample Size**: `{"pre_jul_2024_months": 22, "post_jul_2024_months": 29, "total": 51}`
- **Statistics**: `{"mann_whitney_u": 212.0}` | **p-value**: `0.0428039`
- **Effect Size**: `{"cohens_d": 0.6694}`
- **Interpretation**: Average monthly reported domestic payment fraud value moved from INR 346.2 Cr (pre-Jul 2024) to INR 406.9 Cr (Jul 2024+; Mann-Whitney U p=4.280e-02, d=0.67). Reflects formal RBI reporting definition changes in July 2024 as well as underlying volume growth; not causal.

## ST08 — Public Sector Banks vs Private Sector Banks Gross NPA Ratio Distribution
- **Domain**: Official RBI NPA & Advances (FY 2013-14 to FY 2024-25) (`official`)
- **Test**: Mann-Whitney U Test | **Alpha**: 0.05
- **Null Hypothesis**: H0: PSB and PVB Gross NPA ratios over FY 2013-14 to FY 2024-25 have identical distributions.
- **Alternative Hypothesis**: H1: PSB and PVB Gross NPA ratios differ significantly over the 12-year period.
- **Assumptions**: Annual bank-group macro aggregates (n=12 per group); sequential years are temporally correlated.
- **Sample Size**: `{"psb_years": 12, "pvb_years": 12}`
- **Statistics**: `{"mann_whitney_u": 123.0}` | **p-value**: `0.00353543`
- **Effect Size**: `{"cohens_d": 1.5501}`
- **Interpretation**: PSBs averaged 7.87% Gross NPA (median 8.20%) vs PVBs at 3.41% (median 3.30%; U p=0.0035, Cohen's d=1.55), though the spread narrowed sharply by FY 2024-25.

## ST09 — Correlation Between SCB Gross Advances and Gross NPA Ratio (FY 2013-14 to FY 2024-25)
- **Domain**: Official RBI NPA & Advances (SCBs) (`official`)
- **Test**: Spearman Rank Correlation & Pearson r | **Alpha**: 0.05
- **Null Hypothesis**: H0: No monotonic correlation between SCB Gross Advances and Gross NPA ratio.
- **Alternative Hypothesis**: H1: Significant monotonic association exists between SCB Gross Advances and Gross NPA ratio.
- **Assumptions**: Macro time-series (n=12); correlation reflects co-movement during the credit/cleanup cycle, not causation.
- **Sample Size**: `{"years": 12}`
- **Statistics**: `{"spearman_rho": -0.4126, "pearson_r": -0.5625}` | **p-value**: `0.182564`
- **Effect Size**: `{"r_squared": 0.3164}`
- **Interpretation**: Spearman rho=-0.413 (p=0.1826), Pearson r=-0.562 (p=0.0569). Observational macro co-movement over India's post-AQR cleanup and credit expansion; non-causal.
