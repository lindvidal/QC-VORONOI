"""Hydroclimatic regional classification using INMET/BRainMLI-M homogeneous areas."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import geopandas as gpd
import pandas as pd

from ..config import AREAS_HOMOGENEAS_PATH

REGION_NAME_MAP = {
    "North-east coast": "Northeast coast",
    "South-east": "Southeast",
    "South-east coast": "Southeast coast",
    "Fortaleza": "Northeast coast",
}


def fill_missing_regions(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Assign nearest region polygon to coastal/border points falling outside polygons."""
    missing_mask = gdf["region"].isna()
    if not missing_mask.any():
        return gdf

    valid = gdf[~missing_mask]
    missing = gdf[missing_mask]
    if valid.empty:
        return gdf

    nearest = gpd.sjoin_nearest(
        missing.drop(columns=["region"]),
        valid[["geometry", "region"]],
        how="left",
    )
    nearest = nearest[~nearest.index.duplicated(keep="first")]
    gdf.loc[missing.index, "region"] = nearest["region"]
    return gdf


def assign_hydroclimatic_regions(
    df_info: pd.DataFrame,
    shapefile_path: Optional[Path] = None,
    lat_col: str = "lat",
    lon_col: str = "long",
) -> pd.DataFrame:
    """Assign each station to one of the 7 Brazilian homogeneous rainfall regions."""
    out = df_info.copy()
    if out.empty:
        out["region"] = pd.Series(dtype="object")
        return out

    shp_path = Path(shapefile_path) if shapefile_path is not None else AREAS_HOMOGENEAS_PATH
    if not shp_path.exists():
        raise FileNotFoundError(f"Homogeneous regions shapefile not found: {shp_path}")

    polys = gpd.read_file(shp_path)
    if "region_nam" in polys.columns and "region" not in polys.columns:
        polys = polys.rename(columns={"region_nam": "region"})
    polys["region"] = polys["region"].replace(REGION_NAME_MAP)

    valid_coords = out[lat_col].notna() & out[lon_col].notna()
    if not valid_coords.any():
        out["region"] = None
        return out

    sub = out.loc[valid_coords].drop(columns=["region"], errors="ignore").copy()
    out["region"] = None
    gdf_pts = gpd.GeoDataFrame(
        sub,
        geometry=gpd.points_from_xy(sub[lon_col], sub[lat_col]),
        crs=polys.crs or "EPSG:4674",
    )
    joined = gpd.sjoin(gdf_pts, polys[["region", "geometry"]], how="left", predicate="within")
    joined = joined[~joined.index.duplicated(keep="first")]
    if "index_right" in joined.columns:
        joined = joined.drop(columns=["index_right"])

    if joined["region"].isna().any():
        # Nearest polygon fallback for coastal gauges slightly outside shapefile boundary
        missing_idx = joined.index[joined["region"].isna()]
        pts_proj = joined.loc[missing_idx].drop(columns=["region"]).to_crs("EPSG:5880")
        polys_proj = polys[["region", "geometry"]].to_crs("EPSG:5880")
        nearest_poly = gpd.sjoin_nearest(pts_proj, polys_proj, how="left")
        nearest_poly = nearest_poly[~nearest_poly.index.duplicated(keep="first")]
        joined.loc[missing_idx, "region"] = nearest_poly["region"]
        joined = fill_missing_regions(joined)

    out.loc[joined.index, "region"] = joined["region"]
    return out
