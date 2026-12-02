---
name: statistical-ml-audit
description: >-
  Guides and audits non-parametric statistical testing (Friedman, Wilcoxon, Holm-Bonferroni,
  Nemenyi CD, rank-biserial effect sizes), temporal/spatial dataset drift diagnostics
  (KS, Wasserstein, PSI, KGE decomposition), and machine learning explainability (Permutation
  Feature Importance and SHAP shap.Explanation) using scipy, scikit-learn, and shap.
  Use whenever designing, coding, auditing, or reporting statistical tests or feature attributions.
---

# Statistical Hypothesis Testing, Drift & ML Explainability (`statistical-ml-audit`)

Unifies `statistical-analysis` and `shap` from `K-Dense-AI/scientific-agent-skills`, tailored to **hydroclimatic tabular ML** on your installed Python stack (`numpy`, `pandas`, `scipy.stats`, `scikit-learn`, `shap`).

---

## 1. Non-Parametric Model Comparison Protocol

Precipitation and hydrological residuals exhibit positive skewness, zero-inflation/clipping, heteroscedasticity, and heavy upper tails—violating Gaussian paired $t$-test / repeated-measures ANOVA assumptions (Demšar, 2006; García and Herrera, 2008).

1. **Global Multi-Model Ranking (`scipy.stats.friedmanchisquare`):**
   - Clearly document the **blocking unit** $N$ (e.g., $N = 4,219$ target stations vs. $N = 108$ calendar months vs. $N = 10$ contiguous partitions) and number of models $k$.
   - Report $\chi^2_F$, degrees of freedom ($k - 1$), $p$-value, and the full mean-rank vector $R_j$.
   - **Spatial-dependence caveat:** When blocks are neighboring rain gauges sharing donor covariates, explicitly acknowledge spatial autocorrelation as a statistical limitation that can inflate effective sample size.
2. **Pairwise Post-Hoc Contrasts (`scipy.stats.wilcoxon`):**
   - Apply two-sided Wilcoxon signed-rank tests on paired absolute errors $|X_i - Y_i|$ (after applying physical gauge clipping).
   - Control Family-Wise Error Rate across $m$ comparisons via **Holm–Bonferroni step-down** adjustment (more powerful than Bonferroni and more specific than Nemenyi mean-rank critical difference alone; Benavoli et al., 2016).
   - **Effect Size (Mandatory for large $n$):** With $n > 10^4$ station-months, tiny trivial differences yield $p < 0.001$. Always pair $p$-values with practical magnitude ($\Delta\text{MAE}$ in `mm`, relative `%` gain, and **rank-biserial correlation** $r_{\text{rb}}$).

---

## 2. Holdout Degradation & Distributional Drift Diagnostics

When out-of-sample skill shifts between development validation and an independent temporal holdout:
1. **Decompose Composite Efficiency:** Break $\Delta\text{KGE}$ into $\Delta r$ (phase/pattern correlation), $\Delta\alpha$ ($\sigma_Y/\sigma_X$ dispersion compression), and $\Delta\beta$ ($\bar{Y}/\bar{X}$ volume bias) via `calculateKGE_components`.
2. **Covariate vs. Concept Drift:**
   - Test input shifts between periods per feature using two-sample **Kolmogorov–Smirnov** (`scipy.stats.ks_2samp`), **Wasserstein distance** (`scipy.stats.wasserstein_distance`), or **Population Stability Index (PSI)** (`PSI < 0.10` stable, `0.10–0.25` moderate shift, `> 0.25` substantial regime shift).
   - Stratify residual shifts by season/month and hydroclimatic region to separate localized anomalies (e.g., El Niño / severe drought years) from global overfitting.

---

## 3. ML Feature Attribution (`PFI` vs. `SHAP`)

Read [shap_and_pfi_guide.md](./references/shap_and_pfi_guide.md) before running or interpreting feature importance:
- **Permutation Feature Importance (`sklearn.inspection.permutation_importance`):** Measures drop in predictive skill (e.g., $\Delta\text{KGE}$ or $\Delta\text{MAE}$) on **out-of-sample validation data** (`n_repeats >= 5`, fixed `random_state`). Watch for collinearity dilution among correlated neighbor predictors (`rain_mm_1..5`, `horizontal_dist_1..5`).
- **SHAP (`shap.Explainer` / `shap.TreeExplainer`):** Measures additive contribution to model *predictions* (not error) in model output units. Use modern `shap.Explanation` objects, subsample background/evaluation sets reproducibly for non-tree models (`MLP`, `SVR`), and check additivity (`check_additivity=True` when supported).
