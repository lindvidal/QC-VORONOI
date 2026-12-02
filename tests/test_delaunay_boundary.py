"""Tests for Delaunay boundary handling: nearest-simplex fallback for exterior targets."""

import numpy as np
import pandas as pd
from scipy.spatial import Delaunay
from shapely.geometry import Point

from qc_voronoi.qc.spatial import (
    find_delaunay_neighbors,
    find_knn_neighbors,
    find_nearest_simplex_neighbors,
    run_qc_delaunay,
)


def _build_reference():
    ref_points = pd.DataFrame(
        {
            "gauge_code": ["A", "B", "C", "D"],
            "lat": [0.0, 0.0, 1.0, -9.0],
            "long": [0.0, 1.0, 0.5, -9.0],
        }
    )
    coords = ref_points[["long", "lat"]].to_numpy(dtype=float)
    return ref_points, coords, Delaunay(coords)


def test_interior_target_returns_enclosing_simplex():
    ref_points, coords, tri = _build_reference()
    target = Point(0.3, 0.3)  # strictly inside the A-B-C triangle
    neighbors = find_nearest_simplex_neighbors(target, ref_points, tri)
    assert sorted(neighbors) == ["A", "B", "C"]


def test_exterior_target_falls_back_to_nearest_simplex():
    ref_points, coords, tri = _build_reference()
    # Far outside the hull, nearest simplex must still be A-B-C (never D).
    target = Point(0.5, 2.0)
    neighbors = find_nearest_simplex_neighbors(target, ref_points, tri)
    assert len(neighbors) == 3
    assert "D" not in neighbors


def test_exterior_target_matches_nearest_centroid():
    ref_points, coords, tri = _build_reference()
    target = Point(1.5, 0.0)
    centroids = tri.points[tri.simplices].mean(axis=1)
    d2 = (centroids[:, 0] - target.x) ** 2 + (centroids[:, 1] - target.y) ** 2
    expected_simplex = tri.simplices[int(np.argmin(d2))]
    expected = sorted(ref_points.iloc[expected_simplex]["gauge_code"].astype(str).tolist())
    assert sorted(find_nearest_simplex_neighbors(target, ref_points, tri)) == expected


def test_find_delaunay_neighbors_still_drops_exterior_points():
    ref_points, coords, tri = _build_reference()
    assert find_delaunay_neighbors(Point(0.5, 2.0), ref_points, coords, tri) == []


def test_run_qc_delaunay_classifies_boundary_target():
    """An exterior target must be classified, not silently dropped."""
    gauge_info = pd.DataFrame(
        {
            "gauge_code": ["A", "B", "C", "D", "TGT"],
            "lat": [0.0, 0.0, 1.0, -9.0, 2.0],
            "long": [0.0, 1.0, 0.5, -9.0, 0.5],
            "network": ["CEMADEN"] * 5,
            "region": ["North"] * 5,
        }
    )
    props = {
        "yearly_rainfall": 1200.0,
        "rainfall_events": 60,
        "mean_rainfall_intensity": 10.0,
        "mean_rainfall_depth": 20.0,
        "mean_rainfall_duration": 2.0,
        "mean_dry_time": 1.0,
        "mit_minutes": 30,
        "network": "CEMADEN",
        "region": "North",
    }
    hq_events = pd.DataFrame([{**props, "gauge_code": c} for c in ["A", "B", "C", "D"]])
    tgt_row = pd.Series({**props, "gauge_code": "TGT", "latitude": 2.0, "longitude": 0.5})

    qc = run_qc_delaunay(
        tgt_row, hq_events, 2023, 30, 1.6, 0.8, gauge_info,
        active_factors=None, neighbor_mode="delaunay",
    )
    assert qc, "Exterior target must not be silently dropped"
    assert qc["hybrid_quality"] in ("HQ", "LQ")
    assert np.isfinite(qc["mean_neighbor_dist_km"])


def test_knn_baseline_unchanged():
    ref_points, _, _ = _build_reference()
    neighbors = find_knn_neighbors(2.0, 0.5, ref_points, k=3)
    assert len(neighbors) == 3
    assert "D" not in neighbors
