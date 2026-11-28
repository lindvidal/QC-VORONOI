"""Canonical configuration constants backed by typed environment settings."""

from __future__ import annotations

from .utils.env import get_settings

_SETTINGS = get_settings()

# Canonical paths
ROOT = _SETTINGS.project_root
DATA_RAW = _SETTINGS.data_raw
UNIPLU_HQ_DIR = _SETTINGS.uniplu_hq_dir
UNIPLU_RAW_DIR = _SETTINGS.uniplu_raw_dir
UNIPLU_DIR = UNIPLU_RAW_DIR  # default target dataset alias
PROCESSED_DIR = _SETTINGS.data_processed
PARQUET_DIR = PROCESSED_DIR
SHAPEFILES_DIR = _SETTINGS.shapefiles_path
AREAS_HOMOGENEAS_PATH = _SETTINGS.areas_homogeneas_path
RESULTS_DIR = _SETTINGS.results_dir
FIGURES_DIR = _SETTINGS.figures_dir

# Temporal & network scope
MIN_YEAR = _SETTINGS.min_year
CALIBRATION_START_YEAR = _SETTINGS.calibration_start_year
CALIBRATION_END_YEAR = _SETTINGS.calibration_end_year
TEST_START_YEAR = _SETTINGS.test_start_year
TEST_END_YEAR = _SETTINGS.test_end_year
CALIBRATION_YEARS = list(range(CALIBRATION_START_YEAR, CALIBRATION_END_YEAR + 1))
TEST_YEARS = list(range(TEST_START_YEAR, TEST_END_YEAR + 1))
TARGET_NETWORKS = _SETTINGS.target_networks
CALIBRATION_REF_NETWORKS = _SETTINGS.calibration_ref_networks
CALIBRATION_TARGET_NETWORKS = _SETTINGS.calibration_target_networks
TEST_REF_NETWORKS = _SETTINGS.test_ref_networks
TEST_TARGET_NETWORKS = _SETTINGS.test_target_networks
MIN_REGIONAL_SAMPLES = _SETTINGS.min_regional_samples
HYDROCLIMATIC_REGIONS = (
    "North",
    "Northeast coast",
    "Semiarid",
    "Central",
    "Southeast",
    "Southeast coast",
    "South",
)

# Physical threshold (pluviometer resolution, mm)
PHYSICAL_LIMIT_MM = _SETTINGS.physical_limit_mm

# Rainfall event detection
MITS_MINUTES = [30, 360, 1439]  # 30 min, 6h, 24h
MINIMUM_DEPTH_MM = 1.0
MIN_VALID_DAYS = 305

# QC parameters (Delaunay)
P1_VALUES = [round(1.50 + 0.05 * i, 2) for i in range(7)]  # 1.50 to 1.80
P2_VALUES = [round(0.60 + 0.05 * i, 2) for i in range(7)]  # 0.60 to 0.90

# Level 1 QC filters
ANNUAL_RAIN_MIN = 300
ANNUAL_RAIN_MAX = 3000
MAX_RAIN_EVENT_MM = 40
MIN_DAY_COUNT = 300

# Level 3 hybrid quality threshold (number of HQ factors >= 3 for 4-factor baseline)
QUALITY_THRESHOLD = 3
QUALITY_FACTORS = [
    "yearly_rainfall_quality",
    "rainfall_event_quality",
    "rainfall_intensity_quality",
    "rainfall_duration_quality",
]
ALL_QUALITY_FACTORS = [
    "yearly_rainfall_quality",
    "rainfall_event_quality",
    "rainfall_intensity_quality",
    "rainfall_depth_quality",
    "rainfall_duration_quality",
    "drytime_quality",
]

# Q1 Visualization defaults
FIGURE_DPI = 300
FIGURE_DPI_TIFF = 600
FIGURE_FORMAT = "png"
