"""Level 1 temporal and physical-climatological pre-screening filters."""

from __future__ import annotations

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
) -> bool:
    """Apply Level 1 physical-climatological constraints (annual depth, spike, valid days)."""
    if yearly_rainfall < ANNUAL_RAIN_MIN or yearly_rainfall > ANNUAL_RAIN_MAX:
        return False
    if max_rainfall_depth > MAX_RAIN_EVENT_MM:
        return False
    if day_count < MIN_DAY_COUNT:
        return False
    return True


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
