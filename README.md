# QC-VORONOI

Automated Spatial Quality Control of Subdaily Brazilian Rain Gauges (**CEMADEN** and **Telemetria**) using **Delaunay Point-Out Triangulation**, benchmarked with **UNIPLU-HQ** (`2014–2025`).

## Overview
- **Reference & Ground Truth (`UNIPLU-HQ`):** Quality-screened subdaily stations (`data/raw/UNIPLU-HQ/*.zip`) serving both as the Delaunay spatial reference mesh (with point-out self-exclusion) and as the binary Ground Truth (`HQ` if `(gauge_code, year)` is present in `UNIPLU-HQ`, else `LQ`).
- **Evaluation Target (`UNIPLU-RAW`):** Unfiltered subdaily telemetry (`data/raw/UNIPLU-RAW/*.zip`) containing both `HQ` and `LQ` stations.
- **Scope:** `year >= 2014` (`MIN_YEAR=2014`) and `network in {"CEMADEN", "Telemetria"}`.
- **Two-Stage Temporal, Regional & Network Hygiene:**
  - **7 Homogeneous Regions (`BRainMLI-M` Protocol):** `North`, `Northeast coast`, `Semiarid`, `Central`, `Southeast`, `Southeast coast`, and `South` (`data/shapefiles/areas_homogeneas.shp`), calibrating `(P1_r, P2_r, MIT_r)` and Level 1 bounds per region with Global fallback when `n < 30`.
  - **6-Property Mathematical Selection:** Evaluates `yearly_rainfall`, `rainfall_events`, `mean_rainfall_intensity`, `mean_rainfall_depth`, `mean_rainfall_duration`, and `mean_dry_time` individually and via subset ablation (conservative tie -> `LQ`).
  - **Stage 1 (`2014–2023` Cross-Network Calibration):** Calibrate Global & Regional parameters using `UNIPLU-HQ (CEMADEN)` as the Delaunay reference mesh to evaluate `UNIPLU-RAW (Telemetria)`.
  - **Stage 2 (`2024–2025` Multi-Network Held-Out Test):** Benchmark Regional vs. Global QC and `Delaunay Point-Out` vs. `3-NN` across `CEMADEN`, `Telemetria`, and all 7 regions.

## Repository Structure
```text
QC-VORONOI/
├── .agents/                    # Agent protocols and Q1 rules
├── data/
│   ├── raw/
│   │   ├── UNIPLU-HQ/          # Reference HQ zip archives
│   │   └── UNIPLU-RAW/         # Target HQ+LQ zip archives
│   ├── processed/              # Snappy Parquet tables (year >= 2014)
│   └── shapefiles/             # Geospatial boundaries
├── docs/
│   ├── article_overview.html   # Self-contained English article & workflow overview
│   ├── manuscript/             # IMRaD seed sections & Draw.io methodology diagram
│   ├── planning/               # Methodological guide and design plans
│   ├── references/             # 35 verified Q1 papers (master_literature_review.txt)
│   ├── summary/                # Per-notebook documentation summaries
│   └── telemetry/              # Compiled notebook code & git commit logs
├── experiments/archive/        # Legacy notebooks and historical scripts
├── notebooks/                  # 4-phase reproducible pipeline (1.x–4.x)
├── outputs/
│   ├── figures/manuscript/     # 600 DPI TIFF, vector PDF, 300 DPI PNG
│   └── results/                # Confusion matrices, metrics, CV & test tables
├── scripts/                    # Notebook compiler and git telemetry scripts
├── src/qc_voronoi/             # Core Python package
└── tests/                      # Unit and integration tests (pytest)
```

## 4-Phase Pipeline Notebooks
- `1.1 - Data Engineering - UNIPLU-HQ and UNIPLU-RAW Ingestion.ipynb`
- `1.2 - Data Engineering - Rainfall Event Extraction and Valid Days.ipynb`
- `2.1 - Quality Control - Delaunay Point-Out Reference Mapping.ipynb`
- `2.2 - Quality Control - Spatial Property Evaluation (HQ vs LQ).ipynb`
- `3.1 - Optimization - P1 and P2 Fine-Tuning (2014-2023 Temporal CV).ipynb`
- `3.2 - Optimization - Multi-MIT and Hybrid Factor Selection.ipynb`
- `4.1 - Analytics - Held-Out Evaluation (2024-2025) and Statistical Tests.ipynb`
- `4.2 - Analytics - Geospatial Diagnostics and Q1 Publication Figures.ipynb`

## Quick Start
```bash
cp .env.example .env
pip install -r requirements.txt
pytest -v
pytest -v -m integration
```

### Dependencies
Tracked in [requirements.txt](requirements.txt):
```text
numpy>=1.24.0
pandas>=2.0.0
scipy>=1.10.0
shapely>=2.0.0
geopandas>=0.12.0
pyarrow>=14.0.0
fastparquet>=2024.2.0
openpyxl>=3.1.0
matplotlib>=3.7.0
seaborn>=0.12.0
python-dotenv>=1.0.0
python-docx>=1.0.0
tqdm>=4.66.0
pytest>=7.0.0
ruff>=0.1.0
```
