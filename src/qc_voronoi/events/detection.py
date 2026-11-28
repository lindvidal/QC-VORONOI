"""Subdaily rainfall event discretization by MIT and annual event statistics."""

from __future__ import annotations

import calendar
from typing import Optional

import pandas as pd

from ..config import MINIMUM_DEPTH_MM, PHYSICAL_LIMIT_MM


def _create_rainfall_event(
    gauge_code: str,
    date_hour_begin: pd.Timestamp,
    date_hour_end: pd.Timestamp,
    rain: float,
    rainfall_registers: int,
    rainfall_time_step: pd.Timedelta,
) -> pd.DataFrame:
    date_hour_end_adj = date_hour_end + rainfall_time_step
    dif = date_hour_end_adj - date_hour_begin
    duration_hours = dif.total_seconds() / 3600.0
    intensity = rain / duration_hours if duration_hours > 0 else 0.0
    effective_duration = rainfall_time_step.total_seconds() / 3600.0 * rainfall_registers
    dry_time = max(0.0, duration_hours - effective_duration)
    record = {
        "gauge_code": gauge_code,
        "date_hour_begin": date_hour_begin,
        "rain_mm": rain,
        "duration_hour": duration_hours,
        "intensity_mm_hour": intensity,
        "dry_time_hour": dry_time,
        "rainfall_of_pulses": rainfall_registers,
    }
    return pd.DataFrame([record])


def determine_rainfall_events(
    mit: pd.Timedelta,
    df_rainfall_data: pd.DataFrame,
    rainfall_time_step: pd.Timedelta,
) -> pd.DataFrame:
    """Slice continuous subdaily rainfall series into discrete events using ``mit``."""
    empty_cols = [
        "gauge_code",
        "date_hour_begin",
        "rain_mm",
        "duration_hour",
        "intensity_mm_hour",
        "dry_time_hour",
        "rainfall_of_pulses",
    ]
    if len(df_rainfall_data) < 2:
        return pd.DataFrame(columns=empty_cols)

    events = []
    code = df_rainfall_data.iloc[0]["gauge_code"]
    begin = begin_a = df_rainfall_data.iloc[0]["datetime"]
    rain_count = 0
    tot_rain = 0.0
    n = len(df_rainfall_data) - 1

    for index in range(n):
        row = df_rainfall_data.iloc[index]
        tot_rain += float(row["rain_mm"])
        end_a = begin_a + rainfall_time_step
        begin_b = df_rainfall_data.iloc[index + 1]["datetime"]
        dif = begin_b - end_a
        if dif <= mit:
            rain_count += 1
            begin_a = begin_b
        else:
            begin_a = df_rainfall_data.iloc[index]["datetime"]
            events.append(
                _create_rainfall_event(
                    code, begin, begin_a, tot_rain, rain_count + 1, rainfall_time_step
                )
            )
            begin = begin_a = df_rainfall_data.iloc[index + 1]["datetime"]
            rain_count = 0
            tot_rain = 0.0

    tot_rain += float(df_rainfall_data.iloc[n]["rain_mm"])
    events.append(
        _create_rainfall_event(
            code, begin, begin_a, tot_rain, rain_count + 1, rainfall_time_step
        )
    )
    if events:
        return pd.concat(events, ignore_index=True)
    return pd.DataFrame(columns=empty_cols)


def compute_event_statistics(
    df_events: pd.DataFrame,
    gauge_info: pd.Series,
    mit_minutes: int,
    year: Optional[int] = None,
) -> Optional[dict]:
    """Summarize discrete rainfall events into annual station metrics."""
    df = df_events[df_events["rain_mm"] >= MINIMUM_DEPTH_MM].copy()
    if df.empty:
        return None
    stats = df[["rain_mm", "duration_hour", "intensity_mm_hour", "dry_time_hour"]].describe()
    result = {
        "gauge_code": str(gauge_info["gauge_code"]),
        "city": gauge_info.get("city"),
        "state": gauge_info.get("state"),
        "latitude": gauge_info.get("lat"),
        "longitude": gauge_info.get("long"),
        "elevation": gauge_info.get("elevation"),
        "network": gauge_info.get("network"),
        "mit_minutes": mit_minutes,
        "yearly_rainfall": float(df["rain_mm"].sum()),
        "rainfall_events": int(df.shape[0]),
        "mean_rainfall_depth": float(stats.loc["mean", "rain_mm"]),
        "mean_rainfall_duration": float(stats.loc["mean", "duration_hour"]),
        "mean_rainfall_intensity": float(stats.loc["mean", "intensity_mm_hour"]),
        "mean_dry_time": float(stats.loc["mean", "dry_time_hour"]),
        "sd_rainfall_depth": float(stats.loc["std", "rain_mm"]) if len(df) > 1 else 0.0,
        "sd_rainfall_duration": float(stats.loc["std", "duration_hour"]) if len(df) > 1 else 0.0,
        "sd_rainfall_intensity": float(stats.loc["std", "intensity_mm_hour"]) if len(df) > 1 else 0.0,
        "sd_rainfall_dry_time": float(stats.loc["std", "dry_time_hour"]) if len(df) > 1 else 0.0,
        "max_rainfall_depth": float(stats.loc["max", "rain_mm"]),
        "max_rainfall_duration": float(stats.loc["max", "duration_hour"]),
        "max_rainfall_intensity": float(stats.loc["max", "intensity_mm_hour"]),
        "max_dry_time": float(stats.loc["max", "dry_time_hour"]),
    }
    if year is not None:
        result["year"] = int(year)
    return result


def count_valid_days(df_rainfall: pd.DataFrame) -> int:
    """Count distinct calendar dates with observations."""
    return len(df_rainfall["datetime"].dt.date.unique())


def create_days_record(year: int, code: str, n_days: int) -> pd.DataFrame:
    """Create a record of observed and missing days for a station-year."""
    missing = (366 if calendar.isleap(year) else 365) - n_days
    return pd.DataFrame(
        {"year": [year], "code": [code], "ndays": [n_days], "missing_days": [missing]}
    )


def compute_rainfall_time_step(df_rainfall: pd.DataFrame) -> pd.Timedelta:
    """Infer sampling interval from the first two timestamps."""
    if len(df_rainfall) < 2:
        return pd.Timedelta(15, unit="m")
    return df_rainfall["datetime"].iloc[1] - df_rainfall["datetime"].iloc[0]


def process_station_events(
    df_rainfall: pd.DataFrame,
    mit_minutes: int,
    gauge_info_row: pd.Series,
    year: Optional[int] = None,
) -> Optional[dict]:
    """Filter active rain pulses (>= ``PHYSICAL_LIMIT_MM``) and summarize annual events."""
    rainfall_data = df_rainfall[df_rainfall["rain_mm"] >= PHYSICAL_LIMIT_MM].copy()
    rainfall_data.reset_index(drop=True, inplace=True)
    if len(rainfall_data) < 2:
        return None
    time_step = compute_rainfall_time_step(df_rainfall)
    mit = pd.Timedelta(mit_minutes, unit="m")
    events = determine_rainfall_events(mit, rainfall_data, time_step)
    if events.empty:
        return None
    if year is None and "datetime" in df_rainfall.columns and not df_rainfall.empty:
        year = int(pd.to_datetime(df_rainfall["datetime"]).dt.year.mode().iloc[0])
    return compute_event_statistics(events, gauge_info_row, mit_minutes, year=year)
