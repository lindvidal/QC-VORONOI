"""Structured pipeline logging and timestamped artifact archiving."""

from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path
from typing import Optional, Union

from .env import get_settings

_SETTINGS = get_settings()
ROOT = _SETTINGS.project_root
RESULTS_DIR = _SETTINGS.results_dir
FIGURES_DIR = _SETTINGS.figures_dir
FIGURE_DPI = 300
LOG_FILE = ROOT / "outputs" / "pipeline.log"


def _now() -> datetime:
    return datetime.now().astimezone()


def _ts() -> str:
    return _now().strftime("%Y-%m-%d %H:%M:%S%z")


def _ts_file() -> str:
    return _now().strftime("%Y%m%d_%H%M%S%z")


def _ensure_log() -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not LOG_FILE.exists():
        LOG_FILE.write_text(
            "=== QC-VORONOI Pipeline Log ===\n"
            f"Created at: {_ts()}\n"
            f"{'=' * 60}\n",
            encoding="utf-8",
        )


def _append_log(entry: str) -> None:
    _ensure_log()
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(entry + "\n")


def _archive_path(filepath: Path) -> Path:
    archive_dir = filepath.parent / "archive"
    archive_dir.mkdir(parents=True, exist_ok=True)
    return archive_dir / f"{filepath.stem}_{_ts_file()}{filepath.suffix}"


def save_result(
    df_or_path: Union["pd.DataFrame", Path, str],
    name: str,
    subdir: str = "results",
    sep: str = ";",
    decimal: str = ",",
    index: bool = False,
    archive: bool = True,
) -> Path:
    """Save a DataFrame or file to ``outputs/<subdir>`` with optional archive."""
    import pandas as pd

    clean_name = Path(name).name
    target_dir = RESULTS_DIR if subdir == "results" else (ROOT / "outputs" / subdir)
    target_dir.mkdir(parents=True, exist_ok=True)
    filepath = target_dir / clean_name

    if isinstance(df_or_path, pd.DataFrame):
        if clean_name.endswith(".parquet"):
            df_or_path.to_parquet(filepath, index=index, compression="snappy")
        else:
            df_or_path.to_csv(filepath, sep=sep, decimal=decimal, index=index)
        source_desc = f"DataFrame ({len(df_or_path)} rows)"
    elif isinstance(df_or_path, (str, Path)):
        src = Path(df_or_path)
        if not src.exists():
            raise FileNotFoundError(f"Source not found: {src}")
        shutil.copy2(src, filepath)
        source_desc = f"Copied from {src.name}"
    else:
        raise TypeError(f"Unsupported type: {type(df_or_path)}")

    entry = f"[{_ts()}] SAVED  {subdir}/{clean_name}  |  {source_desc}"
    if archive:
        archived = _archive_path(filepath)
        shutil.copy2(filepath, archived)
        entry += f"\n{'':>27}ARCHIVE {archived.relative_to(ROOT)}"

    _append_log(entry)
    return filepath


def save_figure(
    fig: "plt.Figure",
    name: str,
    subdir: str = "figures",
    dpi: Optional[int] = None,
    archive: bool = False,
    **kwargs,
) -> Path:
    """Save a matplotlib figure under ``outputs/figures`` and record a log entry."""
    clean_name = Path(name).name
    dpi = dpi or FIGURE_DPI
    target_dir = FIGURES_DIR if subdir == "figures" else (ROOT / "outputs" / subdir)
    target_dir.mkdir(parents=True, exist_ok=True)
    filepath = target_dir / clean_name

    fig.savefig(filepath, dpi=dpi, bbox_inches="tight", **kwargs)
    entry = f"[{_ts()}] SAVED  {subdir}/{clean_name}  |  Figure"
    if archive:
        archived = _archive_path(filepath)
        fig.savefig(archived, dpi=dpi, bbox_inches="tight", **kwargs)
        entry += f"\n{'':>27}ARCHIVE {archived.relative_to(ROOT)}"

    _append_log(entry)
    return filepath


def read_log(tail: Optional[int] = None) -> str:
    """Return the full log or the last ``tail`` lines."""
    _ensure_log()
    content = LOG_FILE.read_text(encoding="utf-8")
    if tail is not None:
        lines = content.strip().split("\n")
        return "\n".join(lines[-tail:])
    return content


def clear_log() -> None:
    """Truncate the pipeline log file."""
    _ensure_log()
    LOG_FILE.write_text(
        f"=== QC-VORONOI Pipeline Log ===\nReset at: {_ts()}\n{'=' * 60}\n",
        encoding="utf-8",
    )
