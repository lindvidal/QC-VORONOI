"""Canonical Apache Parquet I/O utilities for QC-VORONOI (Snappy compression)."""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

from ..config import PROCESSED_DIR

logger = logging.getLogger(__name__)


def show_parquet_tables(dir_path: str | Path | None = None) -> list[str]:
    """Print and return a sorted list of ``.parquet`` tables in ``dir_path``."""
    p = Path(dir_path) if dir_path is not None else PROCESSED_DIR
    if not p.exists() or not p.is_dir():
        logger.warning("Directory '%s' does not exist.", p)
        return []
    parquet_files = sorted(p.glob("*.parquet"))
    return [f.stem for f in parquet_files]


def _resolve_parquet_path(
    dir_or_file: str | Path, table_name: str | None = None
) -> Path:
    p = Path(dir_or_file)
    if table_name:
        clean_name = str(table_name).strip().lstrip("/")
        fname = clean_name if clean_name.endswith(".parquet") else f"{clean_name}.parquet"
        is_dir_target = p.is_dir() or not p.suffix or str(dir_or_file).endswith(("/", "\\"))
        return (p / fname) if is_dir_target else (p.parent / fname)
    return p


def read_parquet_table(
    dir_or_file: str | Path,
    table_name: str | None = None,
    columns: list[str] | None = None,
) -> pd.DataFrame:
    """Read a Parquet table into a pandas DataFrame using PyArrow."""
    target_path = _resolve_parquet_path(dir_or_file, table_name=table_name)
    if not target_path.exists():
        raise FileNotFoundError(f"Parquet table not found: {target_path}")
    return pd.read_parquet(target_path, columns=columns, engine="pyarrow")


def load_table(
    table_name: str | Path,
    data_dir: str | Path | None = None,
    columns: list[str] | None = None,
) -> pd.DataFrame:
    """Load a Parquet table from ``data_dir`` or ``PROCESSED_DIR``."""
    if data_dir is not None:
        return read_parquet_table(data_dir, table_name=str(table_name), columns=columns)
    candidate = Path(table_name)
    if candidate.suffix == ".parquet" or candidate.is_absolute():
        return read_parquet_table(candidate, columns=columns)
    return read_parquet_table(PROCESSED_DIR, table_name=str(table_name), columns=columns)


def write_parquet_table(
    df: pd.DataFrame,
    dir_or_file: str | Path | None = None,
    table_name: str | None = None,
    index: bool = False,
    compression: str = "snappy",
) -> Path:
    """Write a non-empty DataFrame to a ``.parquet`` file using Snappy compression."""
    if df is None or len(df) == 0:
        raise ValueError(f"Cannot write empty DataFrame to Parquet table '{table_name}'.")
    base = PROCESSED_DIR if dir_or_file is None else dir_or_file
    target_path = _resolve_parquet_path(base, table_name=table_name)
    target_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(target_path, index=index, engine="pyarrow", compression=compression)
    return target_path


def delete_parquet_table(dir_or_file: str | Path, table_name: str) -> None:
    """Remove a standalone ``.parquet`` file if it exists."""
    target_path = _resolve_parquet_path(dir_or_file, table_name=table_name)
    if target_path.exists():
        target_path.unlink()


__all__ = [
    "_resolve_parquet_path",
    "delete_parquet_table",
    "load_table",
    "read_parquet_table",
    "show_parquet_tables",
    "write_parquet_table",
]
