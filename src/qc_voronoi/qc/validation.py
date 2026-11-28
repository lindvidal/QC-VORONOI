"""Statistical validation methods and strict temporal partition hygiene."""

from __future__ import annotations

from typing import Callable, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from scipy.stats import chi2

from ..config import (
    CALIBRATION_END_YEAR,
    CALIBRATION_START_YEAR,
    P1_VALUES,
    P2_VALUES,
    TEST_END_YEAR,
    TEST_START_YEAR,
)
from .spatial import (
    _build_quality_lookup,
    compute_confusion_matrix,
    fine_tune_p1_p2,
    run_qc_delaunay,
)


def split_temporal_partitions(
    df: pd.DataFrame,
    year_col: str = "year",
    cal_range: Tuple[int, int] = (CALIBRATION_START_YEAR, CALIBRATION_END_YEAR),
    test_range: Tuple[int, int] = (TEST_START_YEAR, TEST_END_YEAR),
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Split a DataFrame into strict non-overlapping calibration (2014-2023) and test (2024-2025) sets."""
    if year_col not in df.columns:
        raise KeyError(f"Column '{year_col}' not found in DataFrame.")
    if cal_range[1] >= test_range[0]:
        raise ValueError(
            f"Temporal leakage detected: calibration range {cal_range} overlaps test range {test_range}."
        )
    cal_df = df[(df[year_col] >= cal_range[0]) & (df[year_col] <= cal_range[1])].copy()
    test_df = df[(df[year_col] >= test_range[0]) & (df[year_col] <= test_range[1])].copy()
    return cal_df, test_df


def bootstrap_ci(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    metric_fn: Callable[[np.ndarray, np.ndarray], float],
    n_iter: int = 5000,
    ci: float = 0.95,
) -> Dict[str, float]:
    """Bootstrap confidence interval for any classification metric."""
    rng = np.random.default_rng()
    n = len(y_true)
    scores = np.zeros(n_iter)
    for i in range(n_iter):
        idx = rng.integers(0, n, size=n)
        scores[i] = metric_fn(y_true[idx], y_pred[idx])
    alpha = (1 - ci) / 2
    lower = float(np.percentile(scores, alpha * 100))
    upper = float(np.percentile(scores, (1 - alpha) * 100))
    return {
        "lower": round(lower, 4),
        "upper": round(upper, 4),
        "mean": round(float(np.mean(scores)), 4),
        "std": round(float(np.std(scores)), 4),
        "ci": ci,
        "n_iter": n_iter,
    }


def _f1_wrapper(y_true, y_pred):
    cm = compute_confusion_matrix(
        y_pred.tolist() if hasattr(y_pred, "tolist") else y_pred,
        y_true.tolist() if hasattr(y_true, "tolist") else y_true,
    )
    return cm.f1


def _precision_wrapper(y_true, y_pred):
    return compute_confusion_matrix(y_pred, y_true).precision


def _recall_wrapper(y_true, y_pred):
    return compute_confusion_matrix(y_pred, y_true).recall


def _accuracy_wrapper(y_true, y_pred):
    return compute_confusion_matrix(y_pred, y_true).accuracy


def bootstrap_all_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    n_iter: int = 5000,
    ci: float = 0.95,
) -> Dict[str, Dict[str, float]]:
    """Bootstrap CI for F1, precision, recall, and accuracy simultaneously."""
    wrappers = {
        "f1": _f1_wrapper,
        "precision": _precision_wrapper,
        "recall": _recall_wrapper,
        "accuracy": _accuracy_wrapper,
    }
    return {name: bootstrap_ci(y_true, y_pred, fn, n_iter=n_iter, ci=ci) for name, fn in wrappers.items()}


def mcnemar_test(
    y_true: np.ndarray,
    pred_a: np.ndarray,
    pred_b: np.ndarray,
) -> Dict:
    """McNemar's test with continuity correction comparing two classifiers."""
    y_true = np.asarray(y_true)
    pred_a = np.asarray(pred_a)
    pred_b = np.asarray(pred_b)

    b = int(np.sum((pred_a == y_true) & (pred_b != y_true)))
    c = int(np.sum((pred_a != y_true) & (pred_b == y_true)))
    denominator = b + c
    if denominator == 0:
        chi2_stat = 0.0
        p_value = 1.0
    else:
        chi2_stat = ((abs(b - c) - 1) ** 2) / denominator
        p_value = float(1 - chi2.cdf(chi2_stat, df=1))

    return {
        "chi2": round(float(chi2_stat), 4),
        "p_value": round(p_value, 4),
        "b_modelA_correct_B_wrong": b,
        "c_modelA_wrong_B_correct": c,
        "n_discordant": b + c,
        "significant": p_value < 0.05,
    }


def temporal_cross_validation(
    df_events: pd.DataFrame,
    df_quality: pd.DataFrame,
    gauge_info: pd.DataFrame,
    mit_minutes: int,
    years: Optional[List[int]] = None,
    p1: float = 1.6,
    p2: float = 0.8,
    df_reference_events: Optional[pd.DataFrame] = None,
) -> pd.DataFrame:
    """Temporal leave-one-year-out CV evaluating each fold against reference years."""
    all_years = sorted(df_events["year"].unique()) if years is None else sorted(years)
    if len(all_years) < 2:
        raise ValueError("Need at least 2 years for temporal CV")

    ref_source = df_reference_events if df_reference_events is not None else df_events
    quality_lookup, keyed_by_year = _build_quality_lookup(df_quality)

    records = []
    for test_year in all_years:
        ref_years = [y for y in all_years if y != test_year]
        ref_df = ref_source[ref_source["year"].isin(ref_years)]
        tgt_df = df_events[df_events["year"] == test_year]

        predictions: List[str] = []
        true_labels: List[str] = []
        for _, tgt_row in tgt_df.iterrows():
            qc = run_qc_delaunay(tgt_row, ref_df, test_year, mit_minutes, p1, p2, gauge_info)
            if qc:
                code = str(tgt_row["gauge_code"])
                key = (code, int(test_year)) if keyed_by_year else code
                predictions.append(qc["hybrid_quality"])
                true_labels.append(quality_lookup.get(key, "LQ"))

        if predictions:
            cm = compute_confusion_matrix(predictions, true_labels)
            records.append(
                {
                    "test_year": test_year,
                    "n_ref_years": len(ref_years),
                    "n_test": len(predictions),
                    "accuracy": cm.accuracy,
                    "precision": cm.precision,
                    "recall": cm.recall,
                    "f1": cm.f1,
                    "tp": cm.tp,
                    "fp": cm.fp,
                    "tn": cm.tn,
                    "fn": cm.fn,
                }
            )

    df_cv = pd.DataFrame(records)
    if not df_cv.empty:
        agg = {
            "test_year": "overall_mean",
            "n_ref_years": int(df_cv["n_ref_years"].mean()),
            "n_test": int(df_cv["n_test"].mean()),
            "accuracy": df_cv["accuracy"].mean(),
            "precision": df_cv["precision"].mean(),
            "recall": df_cv["recall"].mean(),
            "f1": df_cv["f1"].mean(),
            "tp": int(df_cv["tp"].mean()),
            "fp": int(df_cv["fp"].mean()),
            "tn": int(df_cv["tn"].mean()),
            "fn": int(df_cv["fn"].mean()),
            "f1_std": df_cv["f1"].std(),
            "accuracy_std": df_cv["accuracy"].std(),
            "precision_std": df_cv["precision"].std(),
            "recall_std": df_cv["recall"].std(),
        }
        return pd.concat([df_cv, pd.DataFrame([agg])], ignore_index=True)
    return df_cv


def temporal_cv_fine_tune(
    df_events: pd.DataFrame,
    df_quality: pd.DataFrame,
    gauge_info: pd.DataFrame,
    mit_minutes: int,
    years: List[int],
    df_reference_events: Optional[pd.DataFrame] = None,
) -> pd.DataFrame:
    """Nested temporal CV tuning ``(p1, p2)`` on training years and evaluating each held-out fold."""
    ref_source = df_reference_events if df_reference_events is not None else df_events
    quality_lookup, keyed_by_year = _build_quality_lookup(df_quality)
    all_years = sorted(years)
    records = []

    for test_year in all_years:
        ref_years = [y for y in all_years if y != test_year]
        ref_df = ref_source[ref_source["year"].isin(ref_years)]
        tuning = fine_tune_p1_p2(
            df_events=df_events[df_events["year"].isin(ref_years)],
            df_quality=df_quality,
            gauge_info=gauge_info,
            mit_minutes=mit_minutes,
            target_year=ref_years[-1],
            reference_years=ref_years[:-1] if len(ref_years) > 1 else ref_years,
            df_reference_events=ref_source,
        )
        if tuning.empty:
            continue

        best = tuning.loc[tuning["f1"].idxmax()]
        best_p1, best_p2 = float(best["p1"]), float(best["p2"])

        tgt_df = df_events[df_events["year"] == test_year]
        predictions: List[str] = []
        true_labels: List[str] = []
        for _, tgt_row in tgt_df.iterrows():
            qc = run_qc_delaunay(
                tgt_row, ref_df, test_year, mit_minutes, best_p1, best_p2, gauge_info
            )
            if qc:
                code = str(tgt_row["gauge_code"])
                key = (code, int(test_year)) if keyed_by_year else code
                predictions.append(qc["hybrid_quality"])
                true_labels.append(quality_lookup.get(key, "LQ"))

        if predictions:
            cm = compute_confusion_matrix(predictions, true_labels)
            records.append(
                {
                    "test_year": test_year,
                    "best_p1": best_p1,
                    "best_p2": best_p2,
                    "accuracy": cm.accuracy,
                    "precision": cm.precision,
                    "recall": cm.recall,
                    "f1": cm.f1,
                    "tp": cm.tp,
                    "fp": cm.fp,
                    "tn": cm.tn,
                    "fn": cm.fn,
                }
            )

    df_result = pd.DataFrame(records)
    if not df_result.empty:
        agg = {
            "test_year": "overall_mean",
            "best_p1": df_result["best_p1"].mean(),
            "best_p2": df_result["best_p2"].mean(),
            "accuracy": df_result["accuracy"].mean(),
            "precision": df_result["precision"].mean(),
            "recall": df_result["recall"].mean(),
            "f1": df_result["f1"].mean(),
            "f1_std": df_result["f1"].std(),
        }
        df_result = pd.concat([df_result, pd.DataFrame([agg])], ignore_index=True)
    return df_result


def permutation_test(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    metric_fn: Callable = _f1_wrapper,
    n_perm: int = 5000,
) -> Dict:
    """Test whether classifier performance significantly exceeds random label assignment."""
    rng = np.random.default_rng()
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    real_score = float(metric_fn(y_true, y_pred))

    perm_scores = np.zeros(n_perm)
    for i in range(n_perm):
        perm_scores[i] = metric_fn(rng.permutation(y_true), y_pred)

    p_value = float((np.sum(perm_scores >= real_score) + 1) / (n_perm + 1))
    return {
        "real_score": round(real_score, 4),
        "perm_mean": round(float(np.mean(perm_scores)), 4),
        "perm_std": round(float(np.std(perm_scores)), 4),
        "p_value": round(p_value, 4),
        "n_perm": n_perm,
        "significant": p_value < 0.05,
    }


def sensitivity_surface(
    df_events: pd.DataFrame,
    df_quality: pd.DataFrame,
    gauge_info: pd.DataFrame,
    mit_minutes: int,
    target_year: int,
    reference_years: List[int],
    p1_values: Optional[List[float]] = None,
    p2_values: Optional[List[float]] = None,
    df_reference_events: Optional[pd.DataFrame] = None,
) -> pd.DataFrame:
    """Compute sensitivity metrics (Youden's J, MCC, balanced accuracy) over ``(p1, p2)`` grid."""
    _ = p1_values or P1_VALUES
    _ = p2_values or P2_VALUES
    df_grid = fine_tune_p1_p2(
        df_events,
        df_quality,
        gauge_info,
        mit_minutes,
        target_year,
        reference_years,
        df_reference_events=df_reference_events,
    )
    if df_grid.empty:
        return df_grid

    df_grid["youden_index"] = df_grid["recall"] + df_grid["precision"] - 1
    total = df_grid["tp"] + df_grid["fp"] + df_grid["tn"] + df_grid["fn"]
    denom_mcc = np.sqrt(
        (df_grid["tp"] + df_grid["fp"])
        * (df_grid["tp"] + df_grid["fn"])
        * (df_grid["tn"] + df_grid["fp"])
        * (df_grid["tn"] + df_grid["fn"])
    )
    df_grid["mcc"] = np.where(
        denom_mcc > 0,
        (df_grid["tp"] * df_grid["tn"] - df_grid["fp"] * df_grid["fn"]) / denom_mcc,
        0.0,
    )
    df_grid["balanced_accuracy"] = (
        df_grid["recall"] + df_grid["tn"] / (df_grid["tn"] + df_grid["fp"]).replace(0, np.nan)
    ) / 2
    df_grid["f1_std_approx"] = df_grid["f1"] * np.sqrt(
        (1 - df_grid["precision"]) / (df_grid["precision"] * total)
        + (1 - df_grid["recall"]) / (df_grid["recall"] * total)
    )
    return df_grid


def find_plateau_region(
    df_surface: pd.DataFrame,
    metric: str = "f1",
    tolerance: float = 0.01,
) -> pd.DataFrame:
    """Identify the ``(p1, p2)`` plateau within ``tolerance`` of the peak metric."""
    if df_surface.empty:
        return df_surface
    best_val = df_surface[metric].max()
    plateau = df_surface[df_surface[metric] >= best_val - tolerance].copy()
    plateau["delta_to_best"] = best_val - plateau[metric]
    return plateau.sort_values(metric, ascending=False)
