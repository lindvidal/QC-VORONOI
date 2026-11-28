from pathlib import Path

import pandas as pd

from qc_voronoi.config import ALL_QUALITY_FACTORS, AREAS_HOMOGENEAS_PATH
from qc_voronoi.data.regions import assign_hydroclimatic_regions
from qc_voronoi.qc.spatial import (
    analyze_six_properties_and_subsets,
    calibrate_regional_parameters,
    evaluate_hybrid_quality,
    evaluate_raw_against_hq,
    run_qc_delaunay,
    stratified_confusion_by_region,
)
from qc_voronoi.qc.temporal import derive_regional_level1_bounds


def test_assign_hydroclimatic_regions_covers_north_southeast_and_coast():
    if not AREAS_HOMOGENEAS_PATH.exists():
        return
    df_pts = pd.DataFrame(
        {
            "gauge_code": ["N1", "SE1", "SEC1", "SA1"],
            "lat": [-3.1, -19.9, -23.95, -9.4],
            "long": [-60.0, -43.9, -46.33, -40.5],
        }
    )
    assigned = assign_hydroclimatic_regions(df_pts, shapefile_path=AREAS_HOMOGENEAS_PATH)
    reg_map = assigned.set_index("gauge_code")["region"].to_dict()
    assert reg_map["N1"] == "North"
    assert reg_map["SE1"] == "Southeast"
    assert reg_map["SEC1"] == "Southeast coast"
    assert reg_map["SA1"] == "Semiarid"


def test_conservative_tie_breaker_for_six_properties():
    # 3 HQ and 3 LQ out of 6 must resolve conservatively to LQ
    tie_res = {f: ("HQ" if i < 3 else "LQ") for i, f in enumerate(ALL_QUALITY_FACTORS)}
    assert evaluate_hybrid_quality(tie_res) == "LQ"

    win_res = {f: ("HQ" if i < 4 else "LQ") for i, f in enumerate(ALL_QUALITY_FACTORS)}
    assert evaluate_hybrid_quality(win_res) == "HQ"


def test_derive_regional_level1_bounds():
    df_hq = pd.DataFrame(
        {
            "region": ["North"] * 4 + ["Semiarid"] * 4,
            "yearly_rainfall": [2500.0, 2800.0, 3200.0, 3500.0, 220.0, 400.0, 500.0, 600.0],
        }
    )
    bounds = derive_regional_level1_bounds(df_hq)
    assert bounds["North"][1] > 3000.0
    assert bounds["Semiarid"][0] < 300.0


def test_six_properties_ablation_knn_and_regional_fallback():
    gauge_info_hq = pd.DataFrame(
        {
            "gauge_code": ["HQ1", "HQ2", "HQ3", "TARGET_HQ"],
            "lat": [-10.0, -10.0, -8.0, -9.3],
            "long": [-50.0, -48.0, -49.0, -49.0],
            "network": ["CEMADEN", "CEMADEN", "CEMADEN", "CEMADEN"],
            "region": ["North", "North", "Southeast", "North"],
        }
    )
    gauge_info_raw = pd.DataFrame(
        {
            "gauge_code": ["TARGET_HQ", "TARGET_LQ"],
            "lat": [-9.3, -9.4],
            "long": [-49.0, -49.1],
            "network": ["Telemetria", "Telemetria"],
            "region": ["North", "Southeast coast"],
        }
    )
    hq_events = pd.DataFrame(
        [
            {
                "gauge_code": c,
                "year": 2023,
                "mit_minutes": 30,
                "network": "CEMADEN",
                "region": reg,
                "yearly_rainfall": 1200.0,
                "rainfall_events": 60,
                "mean_rainfall_intensity": 10.0,
                "mean_rainfall_depth": 20.0,
                "mean_rainfall_duration": 2.0,
                "mean_dry_time": 1.0,
                "max_rainfall_depth": 30.0,
                "day_count": 350,
            }
            for c, reg in [("HQ1", "North"), ("HQ2", "North"), ("HQ3", "Southeast"), ("TARGET_HQ", "North")]
        ]
    )
    raw_events = pd.DataFrame(
        [
            {
                "gauge_code": "TARGET_HQ",
                "year": 2023,
                "mit_minutes": 30,
                "network": "Telemetria",
                "region": "North",
                "yearly_rainfall": 1180.0,
                "rainfall_events": 58,
                "mean_rainfall_intensity": 9.8,
                "mean_rainfall_depth": 19.5,
                "mean_rainfall_duration": 2.1,
                "mean_dry_time": 1.05,
                "max_rainfall_depth": 25.0,
                "day_count": 355,
            },
            {
                "gauge_code": "TARGET_LQ",
                "year": 2023,
                "mit_minutes": 30,
                "network": "Telemetria",
                "region": "Southeast coast",
                "yearly_rainfall": 150.0,
                "rainfall_events": 10,
                "mean_rainfall_intensity": 2.0,
                "mean_rainfall_depth": 15.0,
                "mean_rainfall_duration": 1.0,
                "mean_dry_time": 12.0,
                "max_rainfall_depth": 15.0,
                "day_count": 355,
            },
        ]
    )
    hq_gt = pd.DataFrame(
        {"gauge_code": ["HQ1", "HQ2", "HQ3", "TARGET_HQ"], "year": [2023] * 4, "true_quality": ["HQ"] * 4}
    )

    qc_del = run_qc_delaunay(
        raw_events.iloc[0], hq_events, 2023, 30, 1.6, 0.8, gauge_info_hq,
        active_factors=ALL_QUALITY_FACTORS, neighbor_mode="delaunay",
    )
    assert qc_del["hybrid_quality"] == "HQ"
    assert qc_del["same_region_neighbors"] == 2  # HQ1 and HQ2 are North, HQ3 is Southeast

    qc_knn = run_qc_delaunay(
        raw_events.iloc[0], hq_events, 2023, 30, 1.6, 0.8, gauge_info_hq,
        active_factors=ALL_QUALITY_FACTORS, neighbor_mode="knn",
    )
    assert qc_knn["hybrid_quality"] == "HQ"

    ev = evaluate_raw_against_hq(
        raw_events, hq_events, hq_gt, gauge_info_hq, gauge_info_raw,
        mit_minutes=30, p1=1.6, p2=0.8, active_factors=ALL_QUALITY_FACTORS,
    )
    reg_sc = stratified_confusion_by_region(ev)
    assert set(reg_sc["region"]) == {"ALL", "North", "Southeast coast"}

    df_indiv, df_subsets = analyze_six_properties_and_subsets(ev, factors=ALL_QUALITY_FACTORS)
    assert len(df_indiv) == 6
    assert not df_subsets.empty

    cal_df = calibrate_regional_parameters(
        raw_events, hq_events, hq_gt, gauge_info_hq, gauge_info_raw,
        global_params={"mit_minutes": 30, "p1": 1.6, "p2": 0.8, "f1": 1.0},
        min_regional_samples=30,
    )
    assert (cal_df["calibration_mode"] == "global_fallback").all()
