"""Data ingestion, Parquet I/O, and Ground Truth utilities."""

from .io_parquet import (
    delete_parquet_table,
    load_table,
    read_parquet_table,
    show_parquet_tables,
    write_parquet_table,
)
from .loader import (
    build_hq_ground_truth,
    get_gauge_data_by_code,
    get_stations_by_network,
    label_raw_with_hq_ground_truth,
    load_daily_data,
    load_gauge_info,
    load_rainfall_data,
)
from .regions import assign_hydroclimatic_regions, fill_missing_regions

__all__ = [
    "assign_hydroclimatic_regions",
    "build_hq_ground_truth",
    "delete_parquet_table",
    "fill_missing_regions",
    "get_gauge_data_by_code",
    "get_stations_by_network",
    "label_raw_with_hq_ground_truth",
    "load_daily_data",
    "load_gauge_info",
    "load_rainfall_data",
    "load_table",
    "read_parquet_table",
    "show_parquet_tables",
    "write_parquet_table",
]
