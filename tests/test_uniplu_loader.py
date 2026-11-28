import io
import zipfile
from pathlib import Path

import pandas as pd
import pytest

from qc_voronoi.config import MIN_YEAR, TARGET_NETWORKS, UNIPLU_HQ_DIR, UNIPLU_RAW_DIR
from qc_voronoi.data.loader import (
    _filter_uniplu_zips,
    _scan_uniplu_zips,
    build_hq_ground_truth,
    label_raw_with_hq_ground_truth,
    load_daily_data,
    load_gauge_info,
    load_rainfall_data,
)


def _write_mock_uniplu_zip(zip_path: Path, info_df: pd.DataFrame, data_df: pd.DataFrame) -> None:
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "w") as zf:
        info_buf = io.BytesIO()
        info_df.to_parquet(info_buf, index=False)
        zf.writestr("table_info.parquet", info_buf.getvalue())

        data_buf = io.BytesIO()
        data_df.to_parquet(data_buf, index=False)
        zf.writestr("table_data.parquet", data_buf.getvalue())


def test_min_year_and_network_filtering_on_mock_zips(tmp_path: Path):
    hq_dir = tmp_path / "UNIPLU-HQ"
    raw_dir = tmp_path / "UNIPLU-RAW"

    # 2013 archive should be ignored when min_year=2014
    info_2013 = pd.DataFrame(
        {
            "gauge_code": ["OLD1"],
            "city": ["X"],
            "state": ["AC"],
            "lat": [-9.9],
            "long": [-67.8],
            "time_step": [10],
            "elevation": [150.0],
            "UTC": [-5],
            "network": ["CEMADEN"],
            "responsible": ["CEMADEN"],
        }
    )
    data_2013 = pd.DataFrame(
        {
            "gauge_code": ["OLD1"],
            "datetime": [pd.Timestamp("2013-05-01 12:00:00")],
            "rain_mm": [2.0],
        }
    )
    _write_mock_uniplu_zip(hq_dir / "AC_2013.zip", info_2013, data_2013)

    # 2023 archive with CEMADEN, Telemetria, and INMET (INMET should be filtered out)
    info_2023_hq = pd.DataFrame(
        {
            "gauge_code": ["HQ_CEM", "HQ_TEL", "HQ_INMET"],
            "city": ["A", "B", "C"],
            "state": ["AC", "AC", "AC"],
            "lat": [-9.9, -10.0, -10.1],
            "long": [-67.8, -67.9, -68.0],
            "time_step": [10, 15, 60],
            "elevation": [150.0, 160.0, 170.0],
            "UTC": [-5, -5, -5],
            "network": ["CEMADEN", "Telemetria", "INMET subdiário"],
            "responsible": ["CEMADEN", "Telemetria", "INMET"],
        }
    )
    data_2023_hq = pd.DataFrame(
        {
            "gauge_code": ["HQ_CEM", "HQ_TEL", "HQ_INMET"],
            "datetime": [pd.Timestamp("2023-01-01 00:00:00")] * 3,
            "rain_mm": [1.0, 2.0, 3.0],
        }
    )
    _write_mock_uniplu_zip(hq_dir / "AC_2023.zip", info_2023_hq, data_2023_hq)

    info_2023_raw = pd.concat(
        [
            info_2023_hq.iloc[:2],
            pd.DataFrame(
                {
                    "gauge_code": ["LQ_TEL"],
                    "city": ["D"],
                    "state": ["AC"],
                    "lat": [-9.95],
                    "long": [-67.85],
                    "time_step": [15],
                    "elevation": [155.0],
                    "UTC": [-5],
                    "network": ["Telemetria"],
                    "responsible": ["Telemetria"],
                }
            ),
        ],
        ignore_index=True,
    )
    data_2023_raw = pd.DataFrame(
        {
            "gauge_code": ["HQ_CEM", "HQ_TEL", "LQ_TEL"],
            "datetime": [pd.Timestamp("2023-01-01 00:00:00")] * 3,
            "rain_mm": [1.0, 2.0, 0.0],
        }
    )
    _write_mock_uniplu_zip(raw_dir / "AC_2023.zip", info_2023_raw, data_2023_raw)

    scanned = _scan_uniplu_zips(source="hq", min_year=MIN_YEAR, data_dir=hq_dir)
    assert [(s, y) for s, y, _ in scanned] == [("AC", 2023)]
    assert _filter_uniplu_zips(source="hq", years=[2013], min_year=MIN_YEAR, data_dir=hq_dir) == []

    gt = build_hq_ground_truth(hq_dir=hq_dir, min_year=MIN_YEAR, networks=TARGET_NETWORKS)
    assert set(gt["gauge_code"]) == {"HQ_CEM", "HQ_TEL"}
    assert (gt["true_quality"] == "HQ").all()

    raw_info = load_gauge_info(source="raw", data_dir=raw_dir, use_cache=False)
    assert set(raw_info["gauge_code"]) == {"HQ_CEM", "HQ_TEL", "LQ_TEL"}

    raw_df = pd.DataFrame({"gauge_code": ["HQ_CEM", "LQ_TEL"], "year": [2023, 2023]})
    labeled = label_raw_with_hq_ground_truth(raw_df, gt)
    assert labeled.set_index("gauge_code")["true_quality"].to_dict() == {
        "HQ_CEM": "HQ",
        "LQ_TEL": "LQ",
    }


@pytest.mark.integration
def test_real_uniplu_hq_and_raw_integration():
    if not (UNIPLU_HQ_DIR.exists() and UNIPLU_RAW_DIR.exists()):
        pytest.skip("UNIPLU-HQ or UNIPLU-RAW directory not found")

    df_hq_info = load_gauge_info(source="hq", states=["AC"], years=[2023], min_year=MIN_YEAR)
    df_raw_info = load_gauge_info(source="raw", states=["AC"], years=[2023], min_year=MIN_YEAR)
    assert not df_hq_info.empty
    assert not df_raw_info.empty
    assert set(df_hq_info["network"]).issubset(set(TARGET_NETWORKS))
    assert set(df_raw_info["network"]).issubset(set(TARGET_NETWORKS))

    gt = build_hq_ground_truth(states=["AC"], years=[2023], min_year=MIN_YEAR, networks=TARGET_NETWORKS)
    assert not gt.empty
    assert (gt["year"] >= MIN_YEAR).all()

    df_rain = load_rainfall_data(source="raw", states=["AC"], years=[2023], sample=2, seed=42)
    assert not df_rain.empty
    assert (df_rain["datetime"].dt.year >= MIN_YEAR).all()

    df_daily = load_daily_data(source="hq", states=["AC"], years=[2023], gauge_codes=df_hq_info["gauge_code"].iloc[:2].tolist())
    assert not df_daily.empty
