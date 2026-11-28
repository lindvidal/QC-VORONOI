"""Runtime environment detection, typed settings, and notebook bootstrap."""

from __future__ import annotations

import logging
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

logger = logging.getLogger(__name__)

try:
    import google.colab  # noqa: F401

    IN_COLAB = True
except ImportError:
    IN_COLAB = False


@dataclass(frozen=True)
class Settings:
    """Typed, immutable project settings and canonical paths."""

    project_root: Path
    data_raw: Path
    uniplu_hq_dir: Path
    uniplu_raw_dir: Path
    data_processed: Path
    shapefiles_path: Path
    areas_homogeneas_path: Path
    figures_dir: Path
    results_dir: Path
    min_year: int
    calibration_start_year: int
    calibration_end_year: int
    test_start_year: int
    test_end_year: int
    target_networks: tuple[str, ...]
    calibration_ref_networks: tuple[str, ...]
    calibration_target_networks: tuple[str, ...]
    test_ref_networks: tuple[str, ...]
    test_target_networks: tuple[str, ...]
    min_regional_samples: int
    physical_limit_mm: float
    random_seed: int


def find_env_path() -> Optional[Path]:
    """Search for a ``.env`` file across common repository locations."""
    candidates = [
        Path("/content/drive/MyDrive/Projetos/QC-VORONOI/.env"),
        Path.cwd() / ".env",
        Path.cwd().parent / ".env",
        Path(__file__).resolve().parents[3] / ".env",
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate.resolve()
    return None


def _resolve_path(var_name: str, default: Path, root: Path) -> Path:
    val = os.getenv(var_name)
    if not val:
        return default
    p = Path(val)
    return p if p.is_absolute() else (root / p).resolve()


def _parse_networks(raw: str) -> tuple[str, ...]:
    items = [part.strip() for part in raw.split(",") if part.strip()]
    return tuple(items) if items else ("CEMADEN", "Telemetria")


def get_settings() -> Settings:
    """Construct typed settings from ``.env`` and environment variables."""
    env_path = find_env_path()
    if env_path is not None:
        load_dotenv(env_path, override=False)

    env_root = os.getenv("PROJECT_ROOT")
    if env_root and Path(env_root).exists():
        root = Path(env_root).resolve()
    elif env_path is not None:
        root = env_path.parent.resolve()
    else:
        root = Path(__file__).resolve().parents[3]

    data_raw = _resolve_path("DATA_RAW", root / "data" / "raw", root)
    shapefiles_dir = _resolve_path("SHAPEFILES_PATH", root / "data" / "shapefiles", root)
    return Settings(
        project_root=root,
        data_raw=data_raw,
        uniplu_hq_dir=_resolve_path("UNIPLU_HQ_DIR", data_raw / "UNIPLU-HQ", root),
        uniplu_raw_dir=_resolve_path("UNIPLU_RAW_DIR", data_raw / "UNIPLU-RAW", root),
        data_processed=_resolve_path("DATA_PROCESSED", root / "data" / "processed", root),
        shapefiles_path=shapefiles_dir,
        areas_homogeneas_path=_resolve_path("AREAS_HOMOGENEAS_PATH", shapefiles_dir / "areas_homogeneas.shp", root),
        figures_dir=_resolve_path("FIGURES_DIR", root / "outputs" / "figures" / "manuscript", root),
        results_dir=_resolve_path("RESULTS_DIR", root / "outputs" / "results", root),
        min_year=int(os.getenv("MIN_YEAR", "2014")),
        calibration_start_year=int(os.getenv("CALIBRATION_START_YEAR", "2014")),
        calibration_end_year=int(os.getenv("CALIBRATION_END_YEAR", "2023")),
        test_start_year=int(os.getenv("TEST_START_YEAR", "2024")),
        test_end_year=int(os.getenv("TEST_END_YEAR", "2025")),
        target_networks=_parse_networks(os.getenv("TARGET_NETWORKS", "CEMADEN,Telemetria")),
        calibration_ref_networks=_parse_networks(os.getenv("CALIBRATION_REF_NETWORKS", "CEMADEN")),
        calibration_target_networks=_parse_networks(os.getenv("CALIBRATION_TARGET_NETWORKS", "Telemetria")),
        test_ref_networks=_parse_networks(os.getenv("TEST_REF_NETWORKS", "CEMADEN,Telemetria")),
        test_target_networks=_parse_networks(os.getenv("TEST_TARGET_NETWORKS", "CEMADEN,Telemetria")),
        min_regional_samples=int(os.getenv("MIN_REGIONAL_SAMPLES", "30")),
        physical_limit_mm=float(os.getenv("PHYSICAL_LIMIT_MM", "0.2")),
        random_seed=int(os.getenv("RANDOM_SEED", "42")),
    )


def setup_environment(install_deps: bool = False, notebook_name: str | None = None) -> dict[str, str]:
    """Configure runtime paths and return environment dictionary for notebooks."""
    if notebook_name:
        os.environ["CURRENT_NOTEBOOK"] = str(notebook_name)

    if IN_COLAB and install_deps:
        logger.info("Running in Colab environment.")

    settings = get_settings()
    for p_dir in (settings.project_root, settings.project_root / "src", settings.project_root / "src" / "qc_voronoi"):
        if p_dir.exists() and str(p_dir) not in sys.path:
            sys.path.insert(0, str(p_dir))

    env_map = {
        "PROJECT_ROOT": str(settings.project_root),
        "DATA_RAW": str(settings.data_raw),
        "UNIPLU_HQ_DIR": str(settings.uniplu_hq_dir),
        "UNIPLU_RAW_DIR": str(settings.uniplu_raw_dir),
        "DATA_PROCESSED": str(settings.data_processed),
        "SHAPEFILES_PATH": str(settings.shapefiles_path),
        "AREAS_HOMOGENEAS_PATH": str(settings.areas_homogeneas_path),
        "RESULTS_DIR": str(settings.results_dir),
        "MIN_REGIONAL_SAMPLES": str(settings.min_regional_samples),
        "FIGURES_DIR": str(settings.figures_dir),
        "MIN_YEAR": str(settings.min_year),
        "CALIBRATION_START_YEAR": str(settings.calibration_start_year),
        "CALIBRATION_END_YEAR": str(settings.calibration_end_year),
        "TEST_START_YEAR": str(settings.test_start_year),
        "TEST_END_YEAR": str(settings.test_end_year),
        "TARGET_NETWORKS": ",".join(settings.target_networks),
        "CALIBRATION_REF_NETWORKS": ",".join(settings.calibration_ref_networks),
        "CALIBRATION_TARGET_NETWORKS": ",".join(settings.calibration_target_networks),
        "TEST_REF_NETWORKS": ",".join(settings.test_ref_networks),
        "TEST_TARGET_NETWORKS": ",".join(settings.test_target_networks),
        "PHYSICAL_LIMIT_MM": str(settings.physical_limit_mm),
    }
    for k, v in env_map.items():
        os.environ.setdefault(k, v)
    return dict(os.environ)


__all__ = ["IN_COLAB", "Settings", "find_env_path", "get_settings", "setup_environment"]
