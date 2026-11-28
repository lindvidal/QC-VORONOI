"""Data loading utilities for QC-VORONOI (UNIPLU-HQ and UNIPLU-RAW >= 2014)."""

from __future__ import annotations

import io
import re
import zipfile
from pathlib import Path
from typing import Dict, List, Literal, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from ..config import MIN_YEAR, TARGET_NETWORKS, UNIPLU_HQ_DIR, UNIPLU_RAW_DIR

DataSource = Literal["hq", "raw"]
_ZIP_PATTERN = re.compile(r"^([A-Z]{2})_(\d{4})\.zip$")


def _resolve_uniplu_dir(
    source: DataSource = "raw", data_dir: Optional[Path] = None
) -> Path:
    """Return the ZIP directory for ``hq`` (UNIPLU-HQ) or ``raw`` (UNIPLU-RAW)."""
    if data_dir is not None:
        return Path(data_dir)
    if source == "hq":
        return UNIPLU_HQ_DIR
    if source == "raw":
        return UNIPLU_RAW_DIR
    raise ValueError(f"Unknown UNIPLU source '{source}'. Expected 'hq' or 'raw'.")


def _is_uniplu_available(
    source: DataSource = "raw", data_dir: Optional[Path] = None
) -> bool:
    """Check whether the requested UNIPLU directory exists and contains ZIP archives."""
    target_dir = _resolve_uniplu_dir(source=source, data_dir=data_dir)
    return target_dir.exists() and any(target_dir.glob("*.zip"))


def _scan_uniplu_zips(
    source: DataSource = "raw",
    min_year: Optional[int] = MIN_YEAR,
    data_dir: Optional[Path] = None,
) -> List[Tuple[str, int, Path]]:
    """Return ``(state, year, zip_path)`` tuples filtered by ``year >= min_year``."""
    target_dir = _resolve_uniplu_dir(source=source, data_dir=data_dir)
    if not target_dir.exists():
        return []

    results: List[Tuple[str, int, Path]] = []
    for p in target_dir.glob("*.zip"):
        match = _ZIP_PATTERN.match(p.name)
        if not match:
            continue
        state, year = match.group(1), int(match.group(2))
        if min_year is not None and year < min_year:
            continue
        results.append((state, year, p))
    return results


def _filter_uniplu_zips(
    source: DataSource = "raw",
    states: Optional[Sequence[str]] = None,
    years: Optional[Sequence[int]] = None,
    min_year: Optional[int] = MIN_YEAR,
    data_dir: Optional[Path] = None,
) -> List[Path]:
    """Filter ZIP paths by optional state list, year list, and ``min_year``."""
    scanned = _scan_uniplu_zips(source=source, min_year=min_year, data_dir=data_dir)
    states_set = {s.upper() for s in states} if states else None
    years_set = {int(y) for y in years if min_year is None or int(y) >= min_year} if years else None

    if years is not None and not years_set:
        return []

    selected: List[Path] = []
    for st, yr, p in scanned:
        if states_set and st not in states_set:
            continue
        if years_set and yr not in years_set:
            continue
        selected.append(p)
    return sorted(selected)


def _filter_by_networks(
    df: pd.DataFrame, networks: Optional[Sequence[str]] = TARGET_NETWORKS
) -> pd.DataFrame:
    """Restrict DataFrame rows to requested operating networks when ``network`` is present."""
    if networks is None or df.empty or "network" not in df.columns:
        return df
    allowed = {str(n).strip() for n in networks}
    return df[df["network"].astype(str).isin(allowed)].copy()


# ─── Public Loaders: Gauge Info & Ground Truth ────────────────────────


def load_gauge_info(
    states: Optional[Sequence[str]] = None,
    years: Optional[Sequence[int]] = None,
    use_cache: bool = True,
    source: DataSource = "raw",
    min_year: Optional[int] = MIN_YEAR,
    networks: Optional[Sequence[str]] = TARGET_NETWORKS,
    data_dir: Optional[Path] = None,
) -> pd.DataFrame:
    """Load station metadata from UNIPLU-HQ or UNIPLU-RAW (``year >= min_year``)."""
    target_dir = _resolve_uniplu_dir(source=source, data_dir=data_dir)
    if not _is_uniplu_available(source=source, data_dir=target_dir):
        raise FileNotFoundError(
            f"UNIPLU-{source.upper()} directory not found or empty: {target_dir}"
        )

    cache_tag = f"ge{min_year}" if min_year is not None else "all"
    cache_file = target_dir / f".cache_table_info_{source}_{cache_tag}.parquet"

    if use_cache and states is None and years is None and cache_file.exists():
        try:
            df = pd.read_parquet(cache_file)
            df["gauge_code"] = df["gauge_code"].astype(str)
            return _filter_by_networks(df, networks).reset_index(drop=True)
        except Exception:
            pass

    zip_paths = _filter_uniplu_zips(
        source=source,
        states=states,
        years=years,
        min_year=min_year,
        data_dir=target_dir,
    )
    empty_cols = [
        "gauge_code", "city", "state", "lat", "long",
        "time_step", "elevation", "UTC", "network", "responsible",
    ]
    if not zip_paths:
        return pd.DataFrame(columns=empty_cols)

    dfs = []
    for zp in zip_paths:
        try:
            with zipfile.ZipFile(zp) as zf:
                if "table_info.parquet" in zf.namelist():
                    dfs.append(pd.read_parquet(io.BytesIO(zf.read("table_info.parquet"))))
        except Exception:
            continue

    if not dfs:
        return pd.DataFrame(columns=empty_cols)

    df = pd.concat(dfs, ignore_index=True)
    df["gauge_code"] = df["gauge_code"].astype(str)
    df.drop_duplicates(subset=["gauge_code"], keep="last", inplace=True)
    df.reset_index(drop=True, inplace=True)

    if use_cache and states is None and years is None and not df.empty:
        try:
            df.to_parquet(cache_file, index=False, compression="snappy")
        except Exception:
            pass

    return _filter_by_networks(df, networks).reset_index(drop=True)


def build_hq_ground_truth(
    states: Optional[Sequence[str]] = None,
    years: Optional[Sequence[int]] = None,
    min_year: Optional[int] = MIN_YEAR,
    networks: Optional[Sequence[str]] = TARGET_NETWORKS,
    hq_dir: Optional[Path] = None,
    require_active_data: bool = True,
) -> pd.DataFrame:
    """Build canonical binary Ground Truth table of ``(gauge_code, year)`` from UNIPLU-HQ.

    Every station-year present in ``UNIPLU-HQ`` (for the selected ``min_year`` and
    ``networks``) receives ``true_quality = 'HQ'``.
    """
    target_dir = _resolve_uniplu_dir(source="hq", data_dir=hq_dir)
    zip_paths = _filter_uniplu_zips(
        source="hq",
        states=states,
        years=years,
        min_year=min_year,
        data_dir=target_dir,
    )
    cols = ["gauge_code", "year", "state", "network", "lat", "long", "elevation", "true_quality"]
    if not zip_paths:
        return pd.DataFrame(columns=cols)

    records = []
    for zp in zip_paths:
        match = _ZIP_PATTERN.match(zp.name)
        if not match:
            continue
        state, year = match.group(1), int(match.group(2))
        try:
            with zipfile.ZipFile(zp) as zf:
                names = set(zf.namelist())
                if "table_info.parquet" not in names:
                    continue
                info_df = pd.read_parquet(io.BytesIO(zf.read("table_info.parquet")))
                if info_df.empty:
                    continue
                info_df["gauge_code"] = info_df["gauge_code"].astype(str)
                info_df = _filter_by_networks(info_df, networks)
                if info_df.empty:
                    continue

                if require_active_data and "table_data.parquet" in names:
                    data_codes = pq.read_table(
                        io.BytesIO(zf.read("table_data.parquet")),
                        columns=["gauge_code"],
                    ).to_pandas()["gauge_code"].astype(str).unique()
                    info_df = info_df[info_df["gauge_code"].isin(data_codes)]
                    if info_df.empty:
                        continue

                info_df = info_df.drop_duplicates(subset=["gauge_code"]).copy()
                info_df["year"] = year
                info_df["state"] = info_df.get("state", state)
                info_df["true_quality"] = "HQ"
                records.append(
                    info_df[[c for c in cols if c in info_df.columns]]
                )
        except Exception:
            continue

    if not records:
        return pd.DataFrame(columns=cols)

    gt_df = pd.concat(records, ignore_index=True)
    gt_df.drop_duplicates(subset=["gauge_code", "year"], inplace=True)
    gt_df.reset_index(drop=True, inplace=True)
    return gt_df


def label_raw_with_hq_ground_truth(
    df_raw: pd.DataFrame, df_hq_gt: pd.DataFrame
) -> pd.DataFrame:
    """Assign ``true_quality`` ('HQ' if ``(gauge_code, year)`` in UNIPLU-HQ else 'LQ')."""
    out = df_raw.copy()
    if out.empty:
        out["true_quality"] = pd.Series(dtype="object")
        return out

    out["gauge_code"] = out["gauge_code"].astype(str)
    out["year"] = out["year"].astype(int)

    if df_hq_gt.empty:
        out["true_quality"] = "LQ"
        return out

    hq_keys = df_hq_gt[["gauge_code", "year"]].drop_duplicates().copy()
    hq_keys["gauge_code"] = hq_keys["gauge_code"].astype(str)
    hq_keys["year"] = hq_keys["year"].astype(int)
    hq_keys["_in_hq"] = True

    merged = out.merge(hq_keys, on=["gauge_code", "year"], how="left")
    merged["true_quality"] = np.where(merged["_in_hq"].eq(True), "HQ", "LQ")
    merged.drop(columns=["_in_hq"], inplace=True)
    return merged


# ─── Public Loaders: Rainfall Time Series Data ────────────────────────


def load_rainfall_data(
    gauge_codes: Optional[Sequence[str]] = None,
    states: Optional[Sequence[str]] = None,
    years: Optional[Sequence[int]] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    sample: Optional[int] = None,
    seed: Optional[int] = None,
    source: DataSource = "raw",
    min_year: Optional[int] = MIN_YEAR,
    networks: Optional[Sequence[str]] = TARGET_NETWORKS,
    data_dir: Optional[Path] = None,
) -> pd.DataFrame:
    """Load subdaily rainfall timeseries from UNIPLU-HQ or UNIPLU-RAW."""
    target_dir = _resolve_uniplu_dir(source=source, data_dir=data_dir)
    if not _is_uniplu_available(source=source, data_dir=target_dir):
        raise FileNotFoundError(
            f"UNIPLU-{source.upper()} directory not found or empty: {target_dir}"
        )

    target_codes = {str(c) for c in gauge_codes} if gauge_codes else None
    df_info = load_gauge_info(
        states=states,
        years=years,
        source=source,
        min_year=min_year,
        networks=networks,
        data_dir=target_dir,
    )
    allowed_codes = set(df_info["gauge_code"].unique())

    if target_codes is not None:
        target_codes = target_codes & allowed_codes
        if not target_codes:
            return pd.DataFrame(columns=["gauge_code", "datetime", "rain_mm"])
    elif networks is not None:
        target_codes = allowed_codes
        if not target_codes:
            return pd.DataFrame(columns=["gauge_code", "datetime", "rain_mm"])

    if sample is not None:
        pool = np.array(sorted(target_codes if target_codes is not None else allowed_codes))
        if len(pool) == 0:
            return pd.DataFrame(columns=["gauge_code", "datetime", "rain_mm"])
        rng = np.random.default_rng(seed)
        sampled = rng.choice(pool, min(sample, len(pool)), replace=False)
        target_codes = set(sampled)

    if gauge_codes and not states and not df_info.empty:
        matched = df_info[df_info["gauge_code"].isin(target_codes)]
        if not matched.empty:
            states = list(matched["state"].dropna().unique())

    if years is None:
        inferred_years = set()
        if start_date:
            inferred_years.add(pd.to_datetime(start_date).year)
        if end_date:
            inferred_years.add(pd.to_datetime(end_date).year)
        if len(inferred_years) == 1:
            years = list(inferred_years)
        elif len(inferred_years) > 1:
            years = list(range(min(inferred_years), max(inferred_years) + 1))

    zip_paths = _filter_uniplu_zips(
        source=source,
        states=states,
        years=years,
        min_year=min_year,
        data_dir=target_dir,
    )
    if not zip_paths:
        return pd.DataFrame(columns=["gauge_code", "datetime", "rain_mm"])

    pieces = []
    codes_list = list(target_codes) if target_codes is not None else None

    for zp in zip_paths:
        try:
            with zipfile.ZipFile(zp) as zf:
                if "table_data.parquet" not in zf.namelist():
                    continue
                stream = io.BytesIO(zf.read("table_data.parquet"))
                filters = [("gauge_code", "in", codes_list)] if codes_list and len(codes_list) <= 500 else None
                table = pq.read_table(
                    stream,
                    columns=["gauge_code", "datetime", "rain_mm"],
                    filters=filters,
                )
                if table.num_rows > 0:
                    df_piece = table.to_pandas()
                    if target_codes is not None and filters is None:
                        df_piece = df_piece[df_piece["gauge_code"].astype(str).isin(target_codes)]
                    if not df_piece.empty:
                        pieces.append(df_piece)
        except Exception:
            continue

    if not pieces:
        return pd.DataFrame(columns=["gauge_code", "datetime", "rain_mm"])

    df = pd.concat(pieces, ignore_index=True)
    df["gauge_code"] = df["gauge_code"].astype(str)
    df["datetime"] = pd.to_datetime(df["datetime"])

    if min_year is not None:
        df = df[df["datetime"].dt.year >= min_year]
    if start_date is not None:
        df = df[df["datetime"] >= pd.to_datetime(start_date)]
    if end_date is not None:
        df = df[df["datetime"] <= pd.to_datetime(end_date)]

    return df.reset_index(drop=True)


def load_daily_data(
    gauge_codes: Optional[Sequence[str]] = None,
    states: Optional[Sequence[str]] = None,
    years: Optional[Sequence[int]] = None,
    source: DataSource = "raw",
    min_year: Optional[int] = MIN_YEAR,
    networks: Optional[Sequence[str]] = TARGET_NETWORKS,
    data_dir: Optional[Path] = None,
) -> pd.DataFrame:
    """Load subdaily UNIPLU records and aggregate to daily rainfall sums."""
    df_rainfall = load_rainfall_data(
        gauge_codes=gauge_codes,
        states=states,
        years=years,
        source=source,
        min_year=min_year,
        networks=networks,
        data_dir=data_dir,
    )
    if df_rainfall.empty:
        return pd.DataFrame(columns=["gauge_code", "date", "rain_mm"])

    df_rainfall["date"] = df_rainfall["datetime"].dt.floor("D")
    return (
        df_rainfall.groupby(["gauge_code", "date"], as_index=False)["rain_mm"]
        .sum()
    )


def get_gauge_data_by_code(df_rainfall: pd.DataFrame, code: str) -> pd.DataFrame:
    """Filter rainfall DataFrame to a single station sorted chronologically."""
    filt = df_rainfall["gauge_code"] == str(code)
    temp = df_rainfall[filt].copy()
    temp.sort_values("datetime", ascending=True, inplace=True)
    temp.reset_index(drop=True, inplace=True)
    return temp


def get_stations_by_network(gauge_info: pd.DataFrame, network: str) -> List[str]:
    """Return unique ``gauge_code`` values belonging to ``network``."""
    filt = gauge_info["network"] == network
    return list(gauge_info[filt]["gauge_code"].unique())


def summarize_yearly_coverage(
    source: DataSource = "raw",
    min_year: Optional[int] = MIN_YEAR,
    networks: Optional[Sequence[str]] = TARGET_NETWORKS,
    data_dir: Optional[Path] = None,
) -> pd.DataFrame:
    """Return per-year station counts by network without loading full time series."""
    zip_paths = _filter_uniplu_zips(
        source=source, min_year=min_year, data_dir=data_dir
    )
    rows: List[Dict] = []
    for zp in zip_paths:
        match = _ZIP_PATTERN.match(zp.name)
        if not match:
            continue
        state, year = match.group(1), int(match.group(2))
        try:
            with zipfile.ZipFile(zp) as zf:
                if "table_info.parquet" not in zf.namelist():
                    continue
                df_info = pd.read_parquet(io.BytesIO(zf.read("table_info.parquet")))
                df_info = _filter_by_networks(df_info, networks)
                for net, grp in df_info.groupby("network"):
                    rows.append({
                        "source": source,
                        "year": year,
                        "state": state,
                        "network": net,
                        "n_stations": grp["gauge_code"].nunique(),
                    })
        except Exception:
            continue
    return pd.DataFrame(rows)
