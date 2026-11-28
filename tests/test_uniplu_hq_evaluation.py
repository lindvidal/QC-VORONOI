import pandas as pd

from qc_voronoi.config import (
    CALIBRATION_REF_NETWORKS,
    CALIBRATION_TARGET_NETWORKS,
    TEST_REF_NETWORKS,
    TEST_TARGET_NETWORKS,
)
from qc_voronoi.qc.spatial import (
    evaluate_raw_against_hq,
    run_qc_delaunay,
    stratified_confusion_by_network,
)


def _make_sample_datasets():
    # Three CEMADEN HQ stations forming a triangle around TARGET_HQ (CEMADEN) and TARGET_TEL_HQ / TARGET_TEL_LQ (Telemetria)
    gauge_info_hq = pd.DataFrame(
        {
            "gauge_code": ["HQ1", "HQ2", "HQ3", "TARGET_HQ", "TARGET_TEL_HQ"],
            "lat": [-10.0, -10.0, -8.0, -9.3, -9.35],
            "long": [-50.0, -48.0, -49.0, -49.0, -49.05],
            "network": ["CEMADEN", "CEMADEN", "CEMADEN", "CEMADEN", "Telemetria"],
        }
    )
    gauge_info_raw = pd.DataFrame(
        {
            "gauge_code": ["TARGET_HQ", "TARGET_TEL_HQ", "TARGET_TEL_LQ"],
            "lat": [-9.3, -9.35, -9.4],
            "long": [-49.0, -49.05, -49.1],
            "network": ["CEMADEN", "Telemetria", "Telemetria"],
        }
    )
    hq_events = pd.DataFrame(
        [
            {
                "gauge_code": c,
                "year": 2023,
                "mit_minutes": 30,
                "network": net,
                "yearly_rainfall": 1200.0,
                "rainfall_events": 60,
                "mean_rainfall_intensity": 10.0,
                "mean_rainfall_duration": 2.0,
                "mean_rainfall_depth": 20.0,
                "mean_dry_time": 1.0,
                "max_rainfall_depth": 30.0,
                "day_count": 350,
            }
            for c, net in [
                ("HQ1", "CEMADEN"),
                ("HQ2", "CEMADEN"),
                ("HQ3", "CEMADEN"),
                ("TARGET_HQ", "CEMADEN"),
                ("TARGET_TEL_HQ", "Telemetria"),
            ]
        ]
    )
    raw_events = pd.DataFrame(
        [
            {
                "gauge_code": "TARGET_HQ",
                "year": 2023,
                "mit_minutes": 30,
                "network": "CEMADEN",
                "yearly_rainfall": 1180.0,
                "rainfall_events": 58,
                "mean_rainfall_intensity": 9.8,
                "mean_rainfall_duration": 2.1,
                "max_rainfall_depth": 25.0,
                "day_count": 355,
            },
            {
                "gauge_code": "TARGET_TEL_HQ",
                "year": 2023,
                "mit_minutes": 30,
                "network": "Telemetria",
                "yearly_rainfall": 1190.0,
                "rainfall_events": 59,
                "mean_rainfall_intensity": 9.9,
                "mean_rainfall_duration": 2.0,
                "max_rainfall_depth": 26.0,
                "day_count": 355,
            },
            {
                "gauge_code": "TARGET_TEL_LQ",
                "year": 2023,
                "mit_minutes": 30,
                "network": "Telemetria",
                "yearly_rainfall": 150.0,  # Fails Level 1 (< 300 mm)
                "rainfall_events": 10,
                "mean_rainfall_intensity": 2.0,
                "mean_rainfall_duration": 1.0,
                "max_rainfall_depth": 15.0,
                "day_count": 355,
            },
        ]
    )
    hq_gt = pd.DataFrame(
        {
            "gauge_code": ["HQ1", "HQ2", "HQ3", "TARGET_HQ", "TARGET_TEL_HQ"],
            "year": [2023, 2023, 2023, 2023, 2023],
            "true_quality": ["HQ", "HQ", "HQ", "HQ", "HQ"],
        }
    )
    return gauge_info_hq, gauge_info_raw, hq_events, raw_events, hq_gt


def test_delaunay_point_out_excludes_target_from_hq_mesh():
    gauge_info_hq, _, hq_events, raw_events, _ = _make_sample_datasets()
    tgt_row = raw_events.iloc[0]
    qc = run_qc_delaunay(
        target_row=tgt_row,
        reference_df=hq_events,
        target_year=2023,
        mit_minutes=30,
        p1=1.6,
        p2=0.8,
        gauge_info=gauge_info_hq,
    )
    assert qc["hybrid_quality"] == "HQ"
    assert qc["mean_neighbor_dist_km"] > 0.0


def test_stage1_cross_network_segregation():
    gauge_info_hq, gauge_info_raw, hq_events, raw_events, hq_gt = _make_sample_datasets()
    df_eval = evaluate_raw_against_hq(
        df_raw_events=raw_events,
        df_hq_events=hq_events,
        df_hq_gt=hq_gt,
        gauge_info_hq=gauge_info_hq,
        gauge_info_raw=gauge_info_raw,
        mit_minutes=30,
        p1=1.6,
        p2=0.8,
        ref_networks=CALIBRATION_REF_NETWORKS,
        target_networks=CALIBRATION_TARGET_NETWORKS,
    )
    # Only Telemetria targets should be evaluated in Stage 1
    assert set(df_eval["gauge_code"]) == {"TARGET_TEL_HQ", "TARGET_TEL_LQ"}
    assert set(df_eval["network"]) == {"Telemetria"}
    preds = df_eval.set_index("gauge_code")["predicted_quality"].to_dict()
    assert preds == {"TARGET_TEL_HQ": "HQ", "TARGET_TEL_LQ": "LQ"}


def test_stage2_multi_network_evaluation_and_stratification():
    gauge_info_hq, gauge_info_raw, hq_events, raw_events, hq_gt = _make_sample_datasets()
    df_eval = evaluate_raw_against_hq(
        df_raw_events=raw_events,
        df_hq_events=hq_events,
        df_hq_gt=hq_gt,
        gauge_info_hq=gauge_info_hq,
        gauge_info_raw=gauge_info_raw,
        mit_minutes=30,
        p1=1.6,
        p2=0.8,
        ref_networks=TEST_REF_NETWORKS,
        target_networks=TEST_TARGET_NETWORKS,
    )
    assert len(df_eval) == 3
    strat = stratified_confusion_by_network(df_eval)
    assert set(strat["network"]) == {"ALL", "CEMADEN", "Telemetria"}
    all_row = strat[strat["network"] == "ALL"].iloc[0]
    assert all_row["accuracy"] == 1.0
    assert all_row["f1"] == 1.0
