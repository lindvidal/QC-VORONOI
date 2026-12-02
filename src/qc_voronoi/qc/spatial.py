"""Level 2 & 3 spatial quality control via Delaunay Point-Out & k-NN benchmarking."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from math import asin, cos, radians, sin, sqrt
from typing import Dict, List, Literal, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
from scipy.spatial import Delaunay
from shapely.geometry import Point

from ..config import (
    ALL_QUALITY_FACTORS,
    ANNUAL_RAIN_MAX,
    ANNUAL_RAIN_MIN,
    MIN_REGIONAL_SAMPLES,
    MITS_MINUTES,
    P1_VALUES,
    P2_VALUES,
    QUALITY_FACTORS,
    QUALITY_THRESHOLD,
)
from .temporal import prefilter_station

NeighborMode = Literal["delaunay", "knn"]

FACTOR_TO_COLS: Dict[str, Tuple[str, str]] = {
    "yearly_rainfall_quality": ("yearly_rainfall", "yearly_rainfall_mean"),
    "rainfall_event_quality": ("rainfall_events", "rainfall_event_mean"),
    "rainfall_intensity_quality": ("mean_rainfall_intensity", "rainfall_intensity_mean"),
    "rainfall_depth_quality": ("mean_rainfall_depth", "rainfall_depth_mean"),
    "rainfall_duration_quality": ("mean_rainfall_duration", "rainfall_duration_mean"),
    "drytime_quality": ("mean_dry_time", "dry_time_mean"),
}


@dataclass
class QCResult:
    """Structured outcome for a single evaluated station-year."""

    gauge_code: str
    year: int
    mit_minutes: int
    p1: float
    p2: float
    predicted_quality: str
    true_quality: Optional[str]
    yearly_rainfall_target: float
    yearly_rainfall_neighbors: float
    n_neighbors: int
    network: Optional[str] = None
    region: Optional[str] = None


@dataclass
class ConfusionMatrix:
    """Binary confusion matrix where positive class defaults to ``HQ``."""

    tp: int = 0
    fp: int = 0
    tn: int = 0
    fn: int = 0

    @property
    def precision(self) -> float:
        denom = self.tp + self.fp
        return self.tp / denom if denom > 0 else 0.0

    @property
    def recall(self) -> float:
        denom = self.tp + self.fn
        return self.tp / denom if denom > 0 else 0.0

    @property
    def accuracy(self) -> float:
        denom = self.tp + self.tn + self.fp + self.fn
        return (self.tp + self.tn) / denom if denom > 0 else 0.0

    @property
    def f1(self) -> float:
        p, r = self.precision, self.recall
        return 2 * p * r / (p + r) if (p + r) > 0 else 0.0

    @property
    def mcc(self) -> float:
        denom = sqrt(
            (self.tp + self.fp)
            * (self.tp + self.fn)
            * (self.tn + self.fp)
            * (self.tn + self.fn)
        )
        return (self.tp * self.tn - self.fp * self.fn) / denom if denom > 0 else 0.0

    @property
    def youden_j(self) -> float:
        specificity = self.tn / (self.tn + self.fp) if (self.tn + self.fp) > 0 else 0.0
        return self.recall + specificity - 1.0


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance in kilometers between two WGS84 points."""
    r_earth_km = 6371.0
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat / 2.0) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2.0) ** 2
    return 2.0 * r_earth_km * asin(sqrt(min(1.0, a)))


def find_delaunay_neighbors(
    target_point: Point,
    reference_points: pd.DataFrame,
    reference_coords: np.ndarray,
    tri: Delaunay,
) -> List[str]:
    """Return the 3 Delaunay simplex vertices enclosing ``target_point``."""
    _ = reference_coords
    simplex_indices = tri.find_simplex(np.array([[target_point.x, target_point.y]]))
    if simplex_indices[0] < 0:
        return []
    simplex = tri.simplices[simplex_indices[0]]
    return reference_points.iloc[simplex]["gauge_code"].astype(str).tolist()


def find_nearest_simplex_neighbors(
    target_point: Point,
    reference_points: pd.DataFrame,
    tri: Delaunay,
) -> List[str]:
    """Return the 3 vertices of the enclosing simplex, or of the nearest simplex.

    For targets inside the convex hull this is identical to
    :func:`find_delaunay_neighbors`. For exterior targets (``find_simplex``
    returns -1), the simplex whose vertex-set centroid is closest to the target
    is selected, preserving the triangulation-based neighborhood definition
    instead of falling back to pure Euclidean k-NN (which may pick clustered
    gauges that do not form a valid Delaunay simplex).
    """
    point_xy = np.array([[target_point.x, target_point.y]])
    simplex_indices = tri.find_simplex(point_xy)
    if simplex_indices[0] >= 0:
        simplex = tri.simplices[simplex_indices[0]]
        return reference_points.iloc[simplex]["gauge_code"].astype(str).tolist()

    # Exterior target: nearest simplex by centroid distance (vectorized).
    centroids = tri.points[tri.simplices].mean(axis=1)  # (n_simplices, 2)
    d2 = (centroids[:, 0] - target_point.x) ** 2 + (centroids[:, 1] - target_point.y) ** 2
    simplex = tri.simplices[int(np.argmin(d2))]
    return reference_points.iloc[simplex]["gauge_code"].astype(str).tolist()


def find_knn_neighbors(
    target_lat: float,
    target_lon: float,
    reference_points: pd.DataFrame,
    k: int = 3,
) -> List[str]:
    """Return the ``k`` nearest reference gauges by great-circle Haversine distance."""
    if reference_points.empty:
        return []
    dists = [
        haversine_km(target_lat, target_lon, float(r["lat"]), float(r["long"]))
        for _, r in reference_points.iterrows()
    ]
    order = np.argsort(dists)[: min(k, len(dists))]
    return reference_points.iloc[order]["gauge_code"].astype(str).tolist()


def compute_neighbor_statistics(
    df_events: pd.DataFrame,
    neighbor_codes: List[str],
    gauge_info: pd.DataFrame,
) -> Dict[str, float]:
    """Aggregate all 6 rainfall-event property means across the selected neighbors."""
    _ = gauge_info
    neighbor_data = df_events[df_events["gauge_code"].astype(str).isin(neighbor_codes)]
    if neighbor_data.empty:
        return {}
    stats: Dict[str, float] = {}
    for target_col, mean_key in FACTOR_TO_COLS.values():
        if target_col in neighbor_data.columns:
            stats[mean_key] = float(neighbor_data[target_col].mean())
    return stats


def evaluate_quality_factor(
    target_value: float, neighbor_mean: float, p1: float, p2: float
) -> str:
    """Classify a single hydrological factor as HQ if within ``[p2 * mean, p1 * mean]``."""
    if neighbor_mean * p2 <= target_value <= neighbor_mean * p1:
        return "HQ"
    return "LQ"


def evaluate_hybrid_quality(
    quality_results: Dict[str, str],
    threshold: Optional[int] = None,
) -> str:
    """Conservative majority vote (ties resolve to LQ: e.g., >=4/6 or >=3/4)."""
    active = [v for k, v in quality_results.items() if k in FACTOR_TO_COLS]
    n_factors = len(active) if active else len(quality_results)
    if threshold is None:
        if n_factors == 4:
            req = QUALITY_THRESHOLD
        else:
            req = (n_factors // 2) + 1
    else:
        req = threshold
    hq_count = sum(1 for v in active if v == "HQ")
    return "HQ" if hq_count >= req else "LQ"


def _resolve_target_coords(
    target_row: pd.Series, gauge_info: pd.DataFrame
) -> Optional[Tuple[str, float, float]]:
    target_code = str(target_row["gauge_code"])
    if "latitude" in target_row.index and "longitude" in target_row.index:
        lat, lon = target_row["latitude"], target_row["longitude"]
        if pd.notna(lat) and pd.notna(lon):
            return target_code, float(lat), float(lon)
    if not gauge_info.empty:
        lt = gauge_info[gauge_info["gauge_code"].astype(str) == target_code]
        if not lt.empty:
            lat, lon = lt.iloc[0]["lat"], lt.iloc[0]["long"]
            if pd.notna(lat) and pd.notna(lon):
                return target_code, float(lat), float(lon)
    return None


def _build_reference_coords(
    reference_df: pd.DataFrame, gauge_info: pd.DataFrame, target_code: str
) -> pd.DataFrame:
    ref_codes = set(reference_df["gauge_code"].astype(str).unique()) - {target_code}
    if not ref_codes:
        return pd.DataFrame(columns=["gauge_code", "lat", "long"])

    if not gauge_info.empty:
        ref_points = gauge_info[gauge_info["gauge_code"].astype(str).isin(ref_codes)].copy()
        ref_points = ref_points.drop_duplicates(subset=["gauge_code"]).dropna(subset=["lat", "long"])
        if not ref_points.empty:
            cols = ["gauge_code", "lat", "long"] + (["region"] if "region" in ref_points.columns else [])
            return ref_points[cols]

    if {"latitude", "longitude"}.issubset(reference_df.columns):
        ref_points = reference_df[reference_df["gauge_code"].astype(str).isin(ref_codes)].copy()
        ref_points = ref_points.rename(columns={"latitude": "lat", "longitude": "long"})
        cols = ["gauge_code", "lat", "long"] + (["region"] if "region" in ref_points.columns else [])
        return ref_points.drop_duplicates(subset=["gauge_code"]).dropna(subset=["lat", "long"])[cols]

    return pd.DataFrame(columns=["gauge_code", "lat", "long"])


def run_qc_delaunay(
    target_row: pd.Series,
    reference_df: pd.DataFrame,
    target_year: int,
    mit_minutes: int,
    p1: float,
    p2: float,
    gauge_info: pd.DataFrame,
    active_factors: Optional[Sequence[str]] = None,
    neighbor_mode: NeighborMode = "delaunay",
) -> Dict[str, object]:
    """Classify ``target_row`` via point-out Delaunay or 3-NN against ``reference_df``.

    In ``delaunay`` mode, targets outside the convex hull of the reference mesh
    resolve to the nearest simplex (vertex-set centroid proximity) instead of
    being dropped; k-NN is used only if the triangulation cannot be constructed.
    """
    _ = target_year, mit_minutes
    resolved = _resolve_target_coords(target_row, gauge_info)
    if resolved is None:
        return {}
    target_code, lat, lon = resolved
    target_point = Point(lon, lat)

    ref_points = _build_reference_coords(reference_df, gauge_info, target_code)
    # FIX: Allow 1+ points if KNN, 3+ if Delaunay
    min_points = 3 if neighbor_mode == "delaunay" else 1
    if len(ref_points) < min_points:
        return {}

    if neighbor_mode == "delaunay":
        coords = ref_points[["long", "lat"]].to_numpy(dtype=float)
        neighbors = []
        try:
            tri = Delaunay(coords)
            # Enclosing simplex; exterior targets resolve to the nearest simplex.
            neighbors = find_nearest_simplex_neighbors(target_point, ref_points, tri)
        except Exception:
            pass
        # k-NN only as last resort when the triangulation itself cannot be built.
        if not neighbors:
            neighbors = find_knn_neighbors(lat, lon, ref_points, k=3)
    elif neighbor_mode == "knn":
        neighbors = find_knn_neighbors(lat, lon, ref_points, k=3)
    else:
        raise ValueError(f"Unknown neighbor_mode '{neighbor_mode}'. Expected 'delaunay' or 'knn'.")

    if not neighbors:
        return {}

    ref_for_stats = reference_df[reference_df["gauge_code"].astype(str) != target_code]
    neighbor_stats = compute_neighbor_statistics(ref_for_stats, neighbors, gauge_info)
    if not neighbor_stats:
        return {}

    all_factors_res: Dict[str, str] = {}
    for factor_name, (target_col, mean_key) in FACTOR_TO_COLS.items():
        if target_col in target_row.index and pd.notna(target_row[target_col]) and mean_key in neighbor_stats:
            all_factors_res[factor_name] = evaluate_quality_factor(
                float(target_row[target_col]), neighbor_stats[mean_key], p1, p2
            )

    chosen = list(active_factors) if active_factors is not None else list(QUALITY_FACTORS)
    subset_res = {k: all_factors_res[k] for k in chosen if k in all_factors_res}
    if not subset_res:
        return {}

    quality: Dict[str, object] = dict(all_factors_res)
    quality["hybrid_quality"] = evaluate_hybrid_quality(subset_res)

    dists = []
    same_reg_count = 0
    target_region = target_row.get("region")
    if target_region is None and not gauge_info.empty and "region" in gauge_info.columns:
        m_tgt = gauge_info[gauge_info["gauge_code"].astype(str) == target_code]
        if not m_tgt.empty:
            target_region = m_tgt.iloc[0]["region"]

    for n_code in neighbors:
        match = ref_points[ref_points["gauge_code"].astype(str) == str(n_code)]
        if not match.empty:
            dists.append(
                haversine_km(lat, lon, float(match.iloc[0]["lat"]), float(match.iloc[0]["long"]))
            )
            if target_region is not None and "region" in match.columns:
                if str(match.iloc[0]["region"]) == str(target_region):
                    same_reg_count += 1

    quality["mean_neighbor_dist_km"] = float(np.mean(dists)) if dists else float("nan")
    quality["same_region_neighbors"] = int(same_reg_count)
    return quality


def compute_confusion_matrix(
    predictions: List[str], true_labels: List[str], positive_class: str = "HQ"
) -> ConfusionMatrix:
    """Compute TP/FP/TN/FN counts between predicted and true quality labels."""
    cm = ConfusionMatrix()
    for pred, true in zip(predictions, true_labels):
        if pred == positive_class and true == positive_class:
            cm.tp += 1
        elif pred == positive_class and true != positive_class:
            cm.fp += 1
        elif pred != positive_class and true != positive_class:
            cm.tn += 1
        else:
            cm.fn += 1
    return cm


def _build_quality_lookup(df_quality: pd.DataFrame) -> Tuple[Dict, bool]:
    """Support both ``(gauge_code, year)`` Ground Truth and legacy ``gauge_code``-only tables."""
    if df_quality.empty:
        return {}, False
    label_col = "true_quality" if "true_quality" in df_quality.columns else "quality"
    if "year" in df_quality.columns:
        lookup = {
            (str(r["gauge_code"]), int(r["year"])): r[label_col]
            for _, r in df_quality.iterrows()
        }
        return lookup, True
    lookup = dict(zip(df_quality["gauge_code"].astype(str), df_quality[label_col]))
    return lookup, False


def fine_tune_p1_p2(
    df_events: pd.DataFrame,
    df_quality: pd.DataFrame,
    gauge_info: pd.DataFrame,
    mit_minutes: int,
    target_year: int,
    reference_years: List[int],
    df_reference_events: Optional[pd.DataFrame] = None,
    ref_networks: Optional[Sequence[str]] = None,
    target_networks: Optional[Sequence[str]] = None,
    active_factors: Optional[Sequence[str]] = None,
    neighbor_mode: NeighborMode = "delaunay",
    p1_values: Optional[Sequence[float]] = None,
    p2_values: Optional[Sequence[float]] = None,
) -> pd.DataFrame:
    """Grid-search ``(p1, p2)`` evaluating target station-years against UNIPLU-HQ mesh."""
    ref_source = df_reference_events if df_reference_events is not None else df_events
    ref_df = ref_source[ref_source["year"].isin(reference_years)]
    tgt_df = df_events[df_events["year"] == target_year]
    if ref_networks is not None and "network" in ref_df.columns:
        ref_df = ref_df[ref_df["network"].isin(ref_networks)]
    if target_networks is not None and "network" in tgt_df.columns:
        tgt_df = tgt_df[tgt_df["network"].isin(target_networks)]
    if "mit_minutes" in ref_df.columns:
        ref_df = ref_df[ref_df["mit_minutes"] == mit_minutes]
    if "mit_minutes" in tgt_df.columns:
        tgt_df = tgt_df[tgt_df["mit_minutes"] == mit_minutes]

    quality_lookup, keyed_by_year = _build_quality_lookup(df_quality)
    p1_grid = list(p1_values) if p1_values is not None else P1_VALUES
    p2_grid = list(p2_values) if p2_values is not None else P2_VALUES

    results = []
    for p1 in p1_grid:
        for p2 in p2_grid:
            predictions: List[str] = []
            true_labels: List[str] = []
            for _, tgt_row in tgt_df.iterrows():
                qc = run_qc_delaunay(
                    tgt_row,
                    ref_df,
                    target_year,
                    mit_minutes,
                    p1,
                    p2,
                    gauge_info,
                    active_factors=active_factors,
                    neighbor_mode=neighbor_mode,
                )
                if qc:
                    code = str(tgt_row["gauge_code"])
                    key = (code, int(target_year)) if keyed_by_year else code
                    predictions.append(str(qc["hybrid_quality"]))
                    true_labels.append(quality_lookup.get(key, "LQ"))
            if predictions:
                cm = compute_confusion_matrix(predictions, true_labels)
                results.append(
                    {
                        "p1": p1,
                        "p2": p2,
                        "accuracy": cm.accuracy,
                        "precision": cm.precision,
                        "recall": cm.recall,
                        "f1": cm.f1,
                        "mcc": cm.mcc,
                        "tp": cm.tp,
                        "fp": cm.fp,
                        "tn": cm.tn,
                        "fn": cm.fn,
                    }
                )
    return pd.DataFrame(results)


def evaluate_raw_against_hq(
    df_raw_events: pd.DataFrame,
    df_hq_events: pd.DataFrame,
    df_hq_gt: pd.DataFrame,
    gauge_info_hq: pd.DataFrame,
    gauge_info_raw: pd.DataFrame,
    mit_minutes: int,
    p1: float,
    p2: float,
    apply_level1_prefilter: bool = True,
    ref_networks: Optional[Sequence[str]] = None,
    target_networks: Optional[Sequence[str]] = None,
    active_factors: Optional[Sequence[str]] = None,
    neighbor_mode: NeighborMode = "delaunay",
    regional_bounds: Optional[Dict[str, Tuple[float, float]]] = None,
    regional_params: Optional[Dict[str, Dict[str, object]]] = None,
) -> pd.DataFrame:
    """Evaluate UNIPLU-RAW station-years using UNIPLU-HQ as spatial mesh and Ground Truth."""
    raw_sub = df_raw_events.copy()
    hq_sub = df_hq_events.copy()
    if target_networks is not None and "network" in raw_sub.columns:
        raw_sub = raw_sub[raw_sub["network"].isin(target_networks)]
    if ref_networks is not None and "network" in hq_sub.columns:
        hq_sub = hq_sub[hq_sub["network"].isin(ref_networks)]

    if regional_params is None:
        if "mit_minutes" in raw_sub.columns:
            raw_sub = raw_sub[raw_sub["mit_minutes"] == mit_minutes]
        if "mit_minutes" in hq_sub.columns:
            hq_sub = hq_sub[hq_sub["mit_minutes"] == mit_minutes]

    merged_info = pd.concat([gauge_info_hq, gauge_info_raw], ignore_index=True).drop_duplicates(
        subset=["gauge_code"]
    )
    gt_lookup, keyed_by_year = _build_quality_lookup(df_hq_gt)

    rows = []
    for _, tgt_row in raw_sub.iterrows():
        code = str(tgt_row["gauge_code"])
        year = int(tgt_row["year"])
        network = tgt_row.get("network")
        region = tgt_row.get("region")
        if region is None and "region" in merged_info.columns:
            m_reg = merged_info[merged_info["gauge_code"].astype(str) == code]
            if not m_reg.empty:
                region = m_reg.iloc[0]["region"]

        # Resolve effective MIT and (p1, p2) when regional calibration dictionary is supplied
        eff_mit, eff_p1, eff_p2 = mit_minutes, p1, p2
        if regional_params is not None and region is not None and str(region) in regional_params:
            rp = regional_params[str(region)]
            eff_mit = int(rp["mit_minutes"])
            eff_p1 = float(rp["p1"])
            eff_p2 = float(rp["p2"])
            if "mit_minutes" in tgt_row.index and int(tgt_row["mit_minutes"]) != eff_mit:
                continue
        elif regional_params is not None and "mit_minutes" in tgt_row.index:
            if int(tgt_row["mit_minutes"]) != mit_minutes:
                continue

        key = (code, year) if keyed_by_year else code
        true_q = gt_lookup.get(key, "LQ")

        rain_min, rain_max = ANNUAL_RAIN_MIN, ANNUAL_RAIN_MAX
        if regional_bounds is not None and region is not None and str(region) in regional_bounds:
            rain_min, rain_max = regional_bounds[str(region)]

        if apply_level1_prefilter and "day_count" in tgt_row.index:
            passed_l1 = prefilter_station(
                float(tgt_row["yearly_rainfall"]),
                float(tgt_row.get("max_rainfall_depth", 0.0)),
                int(tgt_row["day_count"]),
                annual_rain_min=rain_min,
                annual_rain_max=rain_max,
            )
            if not passed_l1:
                rows.append(
                    {
                        "gauge_code": code,
                        "year": year,
                        "network": network,
                        "region": region,
                        "mit_minutes": eff_mit,
                        "p1": eff_p1,
                        "p2": eff_p2,
                        "level1_passed": False,
                        "predicted_quality": "LQ",
                        "true_quality": true_q,
                    }
                )
                continue

        ref_year_df = hq_sub[hq_sub["year"] == year]
        if ref_year_df.empty:
            ref_year_df = hq_sub
        if "mit_minutes" in ref_year_df.columns:
            ref_year_df = ref_year_df[ref_year_df["mit_minutes"] == eff_mit]

        qc = run_qc_delaunay(
            tgt_row,
            ref_year_df,
            year,
            eff_mit,
            eff_p1,
            eff_p2,
            merged_info,
            active_factors=active_factors,
            neighbor_mode=neighbor_mode,
        )
        if not qc:
            continue

        rows.append(
            {
                "gauge_code": code,
                "year": year,
                "network": network,
                "region": region,
                "mit_minutes": eff_mit,
                "p1": eff_p1,
                "p2": eff_p2,
                "level1_passed": True,
                "predicted_quality": qc["hybrid_quality"],
                "true_quality": true_q,
                **{k: v for k, v in qc.items() if k != "hybrid_quality"},
            }
        )
    return pd.DataFrame(rows)


def analyze_six_properties_and_subsets(
    df_eval: pd.DataFrame,
    factors: Optional[Sequence[str]] = None,
    min_subset_size: int = 3,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Rank all 6 rainfall-event properties individually and evaluate subset ablations."""
    avail_factors = [f for f in (factors or ALL_QUALITY_FACTORS) if f in df_eval.columns]
    if df_eval.empty or not avail_factors:
        return pd.DataFrame(), pd.DataFrame()

    valid = df_eval.dropna(subset=avail_factors, how="all").copy()
    y_true = valid["true_quality"].tolist()

    indiv_rows = []
    for f in avail_factors:
        sub = valid.dropna(subset=[f])
        cm = compute_confusion_matrix(sub[f].tolist(), sub["true_quality"].tolist())
        indiv_rows.append(
            {
                "property": f,
                "n_samples": len(sub),
                "f1": cm.f1,
                "mcc": cm.mcc,
                "youden_j": cm.youden_j,
                "precision": cm.precision,
                "recall": cm.recall,
                "accuracy": cm.accuracy,
            }
        )
    df_indiv = pd.DataFrame(indiv_rows).sort_values(["f1", "mcc"], ascending=False).reset_index(drop=True)

    subset_rows = []
    for k in range(min_subset_size, len(avail_factors) + 1):
        req_hq = QUALITY_THRESHOLD if k == 4 else (k // 2) + 1
        for combo in combinations(avail_factors, k):
            sub = valid.dropna(subset=list(combo))
            if sub.empty:
                continue
            hq_counts = (sub[list(combo)] == "HQ").sum(axis=1)
            preds = np.where(hq_counts >= req_hq, "HQ", "LQ").tolist()
            cm = compute_confusion_matrix(preds, sub["true_quality"].tolist())
            subset_rows.append(
                {
                    "subset_size": k,
                    "req_hq_votes": req_hq,
                    "properties": ",".join(combo),
                    "n_samples": len(sub),
                    "f1": cm.f1,
                    "mcc": cm.mcc,
                    "youden_j": cm.youden_j,
                    "precision": cm.precision,
                    "recall": cm.recall,
                    "accuracy": cm.accuracy,
                }
            )
    df_subsets = pd.DataFrame(subset_rows).sort_values(["f1", "mcc"], ascending=False).reset_index(drop=True)
    return df_indiv, df_subsets


def calibrate_regional_parameters(
    df_raw_cal: pd.DataFrame,
    df_hq_cal: pd.DataFrame,
    df_hq_gt: pd.DataFrame,
    gauge_info_hq: pd.DataFrame,
    gauge_info_raw: pd.DataFrame,
    global_params: Dict[str, object],
    regional_bounds: Optional[Dict[str, Tuple[float, float]]] = None,
    min_regional_samples: int = MIN_REGIONAL_SAMPLES,
    mits: Optional[Sequence[int]] = None,
    p1_values: Optional[Sequence[float]] = None,
    p2_values: Optional[Sequence[float]] = None,
    ref_networks: Optional[Sequence[str]] = None,
    target_networks: Optional[Sequence[str]] = None,
    active_factors: Optional[Sequence[str]] = None,
) -> pd.DataFrame:
    """Calibrate ``(P1_r, P2_r, MIT_r)`` per region with Global fallback when ``n < min_regional_samples``."""
    if df_raw_cal.empty or "region" not in df_raw_cal.columns:
        return pd.DataFrame()

    mit_grid = list(mits) if mits is not None else MITS_MINUTES
    p1_grid = list(p1_values) if p1_values is not None else P1_VALUES
    p2_grid = list(p2_values) if p2_values is not None else P2_VALUES

    rows = []
    for region_name, raw_reg in df_raw_cal.groupby("region"):
        reg_str = str(region_name)
        n_station_years = raw_reg[["gauge_code", "year"]].drop_duplicates().shape[0]
        if n_station_years < min_regional_samples:
            rows.append(
                {
                    "region": reg_str,
                    "n_samples": n_station_years,
                    "calibration_mode": "global_fallback",
                    "mit_minutes": int(global_params["mit_minutes"]),
                    "p1": float(global_params["p1"]),
                    "p2": float(global_params["p2"]),
                    "f1": float(global_params.get("f1", 0.0)),
                    "mcc": float(global_params.get("mcc", 0.0)),
                }
            )
            continue

        best_score = -1.0
        best_cfg = {
            "mit_minutes": int(global_params["mit_minutes"]),
            "p1": float(global_params["p1"]),
            "p2": float(global_params["p2"]),
            "f1": 0.0,
            "mcc": 0.0,
        }
        for mit_val in mit_grid:
            for p1 in p1_grid:
                for p2 in p2_grid:
                    ev = evaluate_raw_against_hq(
                        df_raw_events=raw_reg,
                        df_hq_events=df_hq_cal,
                        df_hq_gt=df_hq_gt,
                        gauge_info_hq=gauge_info_hq,
                        gauge_info_raw=gauge_info_raw,
                        mit_minutes=mit_val,
                        p1=p1,
                        p2=p2,
                        ref_networks=ref_networks,
                        target_networks=target_networks,
                        active_factors=active_factors,
                        regional_bounds=regional_bounds,
                    )
                    if ev.empty:
                        continue
                    cm = compute_confusion_matrix(
                        ev["predicted_quality"].tolist(), ev["true_quality"].tolist()
                    )
                    if cm.f1 > best_score:
                        best_score = cm.f1
                        best_cfg = {
                            "mit_minutes": mit_val,
                            "p1": p1,
                            "p2": p2,
                            "f1": cm.f1,
                            "mcc": cm.mcc,
                        }

        rows.append(
            {
                "region": reg_str,
                "n_samples": n_station_years,
                "calibration_mode": "regional" if best_score >= 0 else "global_fallback",
                **best_cfg,
            }
        )
    return pd.DataFrame(rows).sort_values("region").reset_index(drop=True)


def _stratify_by_column(df_eval: pd.DataFrame, col: str, label: str) -> pd.DataFrame:
    if df_eval.empty:
        return pd.DataFrame()
    records = []
    groups = [("ALL", df_eval)]
    if col in df_eval.columns:
        for val, grp in df_eval.groupby(col):
            groups.append((str(val), grp))

    for group_name, grp in groups:
        cm = compute_confusion_matrix(
            grp["predicted_quality"].tolist(), grp["true_quality"].tolist()
        )
        records.append(
            {
                label: group_name,
                "n_samples": len(grp),
                "accuracy": cm.accuracy,
                "precision": cm.precision,
                "recall": cm.recall,
                "f1": cm.f1,
                "mcc": cm.mcc,
                "tp": cm.tp,
                "fp": cm.fp,
                "tn": cm.tn,
                "fn": cm.fn,
            }
        )
    return pd.DataFrame(records)


def stratified_confusion_by_network(df_eval: pd.DataFrame) -> pd.DataFrame:
    """Compute overall and per-network (CEMADEN, Telemetria) confusion metrics."""
    return _stratify_by_column(df_eval, "network", "network")


def stratified_confusion_by_region(df_eval: pd.DataFrame) -> pd.DataFrame:
    """Compute overall and per-region (7 homogeneous areas) confusion metrics."""
    return _stratify_by_column(df_eval, "region", "region")
