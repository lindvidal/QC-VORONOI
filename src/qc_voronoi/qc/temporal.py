"""Level 1 temporal and physical-climatological pre-screening filters."""

from __future__ import annotations

from typing import Dict, Tuple

import pandas as pd

from ..config import (
    ANNUAL_RAIN_MAX,
    ANNUAL_RAIN_MIN,
    MAX_RAIN_EVENT_MM,
    MIN_DAY_COUNT,
    MIN_VALID_DAYS,
)


def check_valid_days(n_days: int) -> bool:
    """Return True if station has at least ``MIN_VALID_DAYS`` valid days."""
    return n_days >= MIN_VALID_DAYS


def prefilter_station(
    yearly_rainfall: float,
    max_rainfall_depth: float,
    day_count: int,
    annual_rain_min: float = ANNUAL_RAIN_MIN,
    annual_rain_max: float = ANNUAL_RAIN_MAX,
) -> bool:
    """Apply Level 1 physical-climatological constraints (annual depth, spike, valid days)."""
    if yearly_rainfall < annual_rain_min or yearly_rainfall > annual_rain_max:
        return False
    if max_rainfall_depth > MAX_RAIN_EVENT_MM:
        return False
    if day_count < MIN_DAY_COUNT:
        return False
    return True


def derive_regional_level1_bounds(
    df_hq_cal: pd.DataFrame,
    region_col: str = "region",
    low_q: float = 0.01,
    high_q: float = 0.99,
    margin: float = 0.10,
) -> Dict[str, Tuple[float, float]]:
    """Derive per-region Level 1 annual rainfall bounds strictly from UNIPLU-HQ calibration data."""
    if df_hq_cal.empty or region_col not in df_hq_cal.columns:
        return {}

    bounds: Dict[str, Tuple[float, float]] = {}
    for region_name, grp in df_hq_cal.groupby(region_col):
        vals = pd.to_numeric(grp["yearly_rainfall"], errors="coerce").dropna()
        if vals.empty:
            continue
        low_val = float(vals.quantile(low_q)) * (1.0 - margin)
        high_val = float(vals.quantile(high_q)) * (1.0 + margin)
        bounds[str(region_name)] = (
            round(max(0.0, low_val), 2),
            round(max(low_val + 1.0, high_val), 2),
        )
    return bounds


def temporal_consistency_check(df_daily: pd.DataFrame, gauge_code: str) -> dict:
    """Compute basic temporal completeness diagnostics for a daily station series."""
    data = df_daily[df_daily["gauge_code"] == gauge_code].copy()
    if data.empty:
        return {"gauge_code": gauge_code, "valid": False, "reason": "no_data"}
    data = data.sort_values("date")
    data["rain_mm"] = pd.to_numeric(data["rain_mm"], errors="coerce")
    total_rain = data["rain_mm"].sum()
    n_days = int(data["rain_mm"].notna().sum())
    n_rainy = int((data["rain_mm"] > 0).sum())
    max_daily = float(data["rain_mm"].max())
    gaps = data["date"].diff().dt.days
    max_gap = float(gaps.max()) if len(gaps) > 1 else 0.0
    return {
        "gauge_code": gauge_code,
        "total_days": len(data),
        "valid_days": n_days,
        "rainy_days": n_rainy,
        "total_rainfall_mm": float(total_rain),
        "max_daily_rainfall_mm": max_daily,
        "max_gap_days": max_gap,
        "valid": n_days >= MIN_DAY_COUNT and total_rain >= ANNUAL_RAIN_MIN,
    }
