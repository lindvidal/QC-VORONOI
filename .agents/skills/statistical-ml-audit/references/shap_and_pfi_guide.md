# SHAP & Permutation Feature Importance Reference Guide

Technical reference for [SKILL.md](../SKILL.md) avoiding common attribution pitfalls in correlated spatial/hydroclimatic predictor matrices.

---

## 1. Permutation Feature Importance (PFI) vs. SHAP

| Dimension | Permutation Importance (PFI) | SHAP (`shap.Explanation`) |
|---|---|---|
| **What it measures** | Degradation in **true predictive skill** ($\Delta\text{KGE}$, $\Delta\text{MAE}$) when a feature's link to $y$ is broken | Marginal additive contribution $\phi_j$ of each feature to the **model output** $\hat{y}_i - \mathbb{E}[\hat{y}]$ |
| **Partition to use** | **Validation / Holdout set** (reveals features critical for out-of-sample generalization) | Validation set (with background masker drawn from **Training set**) |
| **Collinearity behavior** | Correlated features (e.g., `rain_mm_1` & `rain_mm_2`, or `lat_target` & `region_*`) share signal $\rightarrow$ permuting one alone can understate group importance (check grouped permutation if needed) | `TreeExplainer(feature_perturbation="interventional")` splits credit across correlated splits used by the fitted model |
| **Units** | Metric units (e.g., KGE drop or `mm` MAE increase) | Native target units (`mm` for standard regression; log-margin for Tweedie/log-link unless `model_output="raw"` / transformed) |

---

## 2. Clean Modern SHAP Pattern (`shap >= 0.42`)

```python
import numpy as np
import shap

rng = np.random.default_rng(42)
bg_idx = rng.choice(len(X_train), size=min(200, len(X_train)), replace=False)
eval_idx = rng.choice(len(X_val), size=min(2000, len(X_val)), replace=False)

X_bg = X_train[bg_idx]
X_ev = X_val[eval_idx]

# Tree models (XGBRegressor, GradientBoostingRegressor, RandomForestRegressor):
# Note: for XGBoost with Tweedie objective, verify whether output is log-margin or raw response.
explainer = shap.TreeExplainer(model, data=X_bg, feature_names=feature_names)
explanation = explainer(X_ev)  # returns shap.Explanation (.values, .base_values, .data)

# Model-agnostic fallback for MLPRegressor / SVR (use small K-means or sample masker):
# masker = shap.maskers.Independent(X_bg, max_samples=100)
# explainer = shap.PermutationExplainer(model.predict, masker, feature_names=feature_names)
# explanation = explainer(X_ev[:500])

mean_abs_shap = np.abs(explanation.values).mean(axis=0)
```

---

## 3. Critical Pitfalls to Check
1. **XGBoost Tweedie / Log-Link Units:** `XGBRegressor` with `reg:tweedie` returns SHAP values in **log-link margin space** by default in `TreeExplainer`, whereas `GradientBoostingRegressor` (`huber` / `squared_error`) returns SHAP values in **mm**. Never compare raw unnormalized `mean(|SHAP|)` magnitudes across models with different link functions—normalize each model's vector to relative percentage share (`100 * mean_abs_shap / mean_abs_shap.sum()`) when comparing architectures side by side!
2. **Reporting Hygiene:** Always state the exact sample size (`n`), background masker size, random seed, and whether importance is PFI ($\Delta\text{KGE}$) or normalized `mean(|SHAP|)`.
