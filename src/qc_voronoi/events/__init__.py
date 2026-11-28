"""Rainfall event discretization and summary statistics."""

from .detection import (
    compute_event_statistics,
    compute_rainfall_time_step,
    count_valid_days,
    create_days_record,
    determine_rainfall_events,
    process_station_events,
)

__all__ = [
    "compute_event_statistics",
    "compute_rainfall_time_step",
    "count_valid_days",
    "create_days_record",
    "determine_rainfall_events",
    "process_station_events",
]
