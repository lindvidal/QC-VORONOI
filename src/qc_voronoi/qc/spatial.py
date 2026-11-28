"""Level 2 & 3 spatial quality control via Delaunay Point-Out triangulation."""

from __future__ import annotations

from dataclasses import dataclass
from math import asin, cos, radians, sin, sqrt
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
from scipy.spatial import Delaunay
from shapely.geometry import Point

from ..config import P1_VALUES, P2_VALUES, QUALITY_THRESHOLD
from .temporal import prefilter_station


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
    simplex_indices = tri.find_simplex(np.array([[target_point.x, target_point.y]]))
    if simplex_indices[0] < 0:
        return []
    simplex = tri.simplices[simplex_indices[0]]
    return reference_points.iloc[simplex]["gauge_code"].astype(str).tolist()


def compute_neighbor_statistics(
    df_events: pd.DataFrame,
    neighbor_codes: List[str],
    gauge_info: pd.DataFrame,
) -> Dict[str, float]:
    """Aggregate event property means across the enclosing Delaunay vertices."""
    neighbor_data = df_events[df_events["gauge_code"].astype(str).isin(neighbor_codes)]
    if neighbor_data.empty:
        return {}
    return {
        "yearly_rainfall_mean": float(neighbor_data["yearly_rainfall"].mean()),
        "rainfall_event_mean": float(neighbor_data["rainfall_events"].mean()),
        "rainfall_intensity_mean": float(neighbor_data["mean_rainfall_intensity"].mean()),
        "rainfall_depth_mean": float(neighbor_data["mean_rainfall_depth"].mean()),
        "rainfall_duration_mean": float(neighbor_data["mean_rainfall_duration"].mean()),
        "dry_time_mean": float(neighbor_data["mean_dry_time"].mean()),
    }


def evaluate_quality_factor(
    target_value: float, neighbor_mean: float, p1: float, p2: float
) -> str:
    """Classify a single hydrological factor as HQ if within ``[p2 * mean, p1 * mean]``."""
    if neighbor_mean * p2 <= target_value <= neighbor_mean * p1:
        return "HQ"
    return "LQ"


def evaluate_hybrid_quality(quality_results: Dict[str, str]) -> str:
    """Majority-vote Level 3 classification (HQ when >= ``QUALITY_THRESHOLD`` factors pass)."""
    hq_count = sum(1 for v in quality_results.values() if v == "HQ")
    if hq_count >= QUALITY_THRESHOLD:
        return "HQ"
    return "LQ"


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
            return ref_points[["gauge_code", "lat", "long"]]

    if {"latitude", "longitude"}.issubset(reference_df.columns):
        ref_points = reference_df[reference_df["gauge_code"].astype(str).isin(ref_codes)].copy()
        ref_points = ref_points.rename(columns={"latitude": "lat", "longitude": "long"})
        return ref_points.drop_duplicates(subset=["gauge_code"]).dropna(subset=["lat", "long"])[
            ["gauge_code", "lat", "long"]
        ]

    return pd.DataFrame(columns=["gauge_code", "lat", "long"])


def run_qc_delaunay(
    target_row: pd.Series,
    reference_df: pd.DataFrame,
    target_year: int,
    mit_minutes: int,
    p1: float,
    p2: float,
    gauge_info: pd.DataFrame,
) -> Dict[str, str]:
    """Classify ``target_row`` using a point-out Delaunay mesh built from ``reference_df`` (UNIPLU-HQ)."""
    resolved = _resolve_target_coords(target_row, gauge_info)
    if resolved is None:
        return {}
    target_code, lat, lon = resolved
    target_point = Point(lon, lat)

    ref_points = _build_reference_coords(reference_df, gauge_info, target_code)
    if len(ref_points) < 3:
        return {}

    coords = ref_points[["long", "lat"]].to_numpy(dtype=float)
    try:
        tri = Delaunay(coords)
    except Exception:
        return {}

    neighbors = find_delaunay_neighbors(target_point, ref_points, coords, tri)
    if not neighbors:
        return {}

    ref_for_stats = reference_df[reference_df["gauge_code"].astype(str) != target_code]
    neighbor_stats = compute_neighbor_statistics(ref_for_stats, neighbors, gauge_info)
    if not neighbor_stats:
        return {}

    quality = {
        "yearly_rainfall_quality": evaluate_quality_factor(
            float(target_row["yearly_rainfall"]), neighbor_stats["yearly_rainfall_mean"], p1, p2
        ),
        "rainfall_event_quality": evaluate_quality_factor(
            float(target_row["rainfall_events"]), neighbor_stats["rainfall_event_mean"], p1, p2
        ),
        "rainfall_intensity_quality": evaluate_quality_factor(
            float(target_row["mean_rainfall_intensity"]), neighbor_stats["rainfall_intensity_mean"], p1, p2
        ),
        "rainfall_duration_quality": evaluate_quality_factor(
            float(target_row["mean_rainfall_duration"]), neighbor_stats["rainfall_duration_mean"], p1, p2
        ),
    }
    quality["hybrid_quality"] = evaluate_hybrid_quality(quality)
    dists = []
    for n_code in neighbors:
        match = ref_points[ref_points["gauge_code"].astype(str) == str(n_code)]
        if not match.empty:
            dists.append(
                haversine_km(lat, lon, float(match.iloc[0]["lat"]), float(match.iloc[0]["long"]))
            )
    quality["mean_neighbor_dist_km"] = float(np.mean(dists)) if dists else float("nan")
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
    results = []
    for p1 in P1_VALUES:
        for p2 in P2_VALUES:
            predictions: List[str] = []
            true_labels: List[str] = []
            for _, tgt_row in tgt_df.iterrows():
                qc = run_qc_delaunay(
                    tgt_row, ref_df, target_year, mit_minutes, p1, p2, gauge_info
                )
                if qc:
                    code = str(tgt_row["gauge_code"])
                    key = (code, int(target_year)) if keyed_by_year else code
                    predictions.append(qc["hybrid_quality"])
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
) -> pd.DataFrame:
    """Evaluate UNIPLU-RAW station-years using UNIPLU-HQ as both Delaunay mesh and Ground Truth."""
    raw_sub = df_raw_events.copy()
    hq_sub = df_hq_events.copy()
    if "mit_minutes" in raw_sub.columns:
        raw_sub = raw_sub[raw_sub["mit_minutes"] == mit_minutes]
    if "mit_minutes" in hq_sub.columns:
        hq_sub = hq_sub[hq_sub["mit_minutes"] == mit_minutes]
    if target_networks is not None and "network" in raw_sub.columns:
        raw_sub = raw_sub[raw_sub["network"].isin(target_networks)]
    if ref_networks is not None and "network" in hq_sub.columns:
        hq_sub = hq_sub[hq_sub["network"].isin(ref_networks)]

    merged_info = pd.concat([gauge_info_hq, gauge_info_raw], ignore_index=True).drop_duplicates(
        subset=["gauge_code"]
    )
    gt_lookup, keyed_by_year = _build_quality_lookup(df_hq_gt)

    rows = []
    for _, tgt_row in raw_sub.iterrows():
        code = str(tgt_row["gauge_code"])
        year = int(tgt_row["year"])
        network = tgt_row.get("network")
        key = (code, year) if keyed_by_year else code
        true_q = gt_lookup.get(key, "LQ")

        if apply_level1_prefilter and "day_count" in tgt_row.index:
            passed_l1 = prefilter_station(
                float(tgt_row["yearly_rainfall"]),
                float(tgt_row.get("max_rainfall_depth", 0.0)),
                int(tgt_row["day_count"]),
            )
            if not passed_l1:
                rows.append(
                    {
                        "gauge_code": code,
                        "year": year,
                        "network": network,
                        "mit_minutes": mit_minutes,
                        "p1": p1,
                        "p2": p2,
                        "level1_passed": False,
                        "predicted_quality": "LQ",
                        "true_quality": true_q,
                    }
                )
                continue

        ref_year_df = hq_sub[hq_sub["year"] == year]
        if ref_year_df.empty:
            ref_year_df = hq_sub
        qc = run_qc_delaunay(
            tgt_row, ref_year_df, year, mit_minutes, p1, p2, merged_info
        )
        if not qc:
            continue

        rows.append(
            {
                "gauge_code": code,
                "year": year,
                "network": network,
                "mit_minutes": mit_minutes,
                "p1": p1,
                "p2": p2,
                "level1_passed": True,
                "predicted_quality": qc["hybrid_quality"],
                "true_quality": true_q,
                **{k: v for k, v in qc.items() if k != "hybrid_quality"},
            }
        )
    return pd.DataFrame(rows)


def stratified_confusion_by_network(df_eval: pd.DataFrame) -> pd.DataFrame:
    """Compute overall and per-network (CEMADEN, Telemetria) confusion metrics."""
    if df_eval.empty:
        return pd.DataFrame()

    records = []
    groups = [("ALL", df_eval)]
    if "network" in df_eval.columns:
        for net, grp in df_eval.groupby("network"):
            groups.append((str(net), grp))

    for group_name, grp in groups:
        cm = compute_confusion_matrix(
            grp["predicted_quality"].tolist(), grp["true_quality"].tolist()
        )
        records.append(
            {
                "network": group_name,
                "n_samples": len(grp),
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
    return pd.DataFrame(records)
