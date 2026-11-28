# GEMINI Context Hub

Welcome to the **QC-VORONOI** workspace (`d:\Projetos\QC-VORONOI`). Every AI agent operating inside this repository must adhere to these architectural, statistical, and editorial standards.

## 1. Project Goal
**QC-VORONOI** evaluates an automated unsupervised spatial quality control algorithm (**Delaunay Point-Out Triangulation**) across Brazilian subdaily rain gauge networks (**CEMADEN** and **Telemetria**) from **2014 onward** (`MIN_YEAR = 2014`).
- **`UNIPLU-HQ`** (`data/raw/UNIPLU-HQ/*.zip`) serves a **dual role**:
  1. **Spatial Reference Mesh:** vertices for Delaunay Point-Out triangulation (strictly excluding `gauge_code != target_code` to prevent self-leakage).
  2. **Binary Ground Truth:** a `(gauge_code, year)` pair is labeled `HQ` if present in `UNIPLU-HQ`, and `LQ` otherwise.
- **`UNIPLU-RAW`** (`data/raw/UNIPLU-RAW/*.zip`) supplies the target telemetry series (containing both `HQ` and `LQ` gauges) evaluated against `UNIPLU-HQ`.

## 2. Execution Hierarchy (The 4 Phases)
Notebooks under `notebooks/` and modules under `src/qc_voronoi/` map strictly to four chronological phases:
- **Phase 1 (Data Engineering — `1.x`):** Ingest `UNIPLU-HQ` and `UNIPLU-RAW` (`year >= 2014`, `network in ["CEMADEN", "Telemetria"]`), build the `(gauge_code, year)` Ground Truth, discretize rainfall events by MIT (`30`, `360`, `1439` min), count valid days, and persist Parquet tables (Snappy) under `data/processed/`.
- **Phase 2 (Spatial Quality Control — `2.x`):** Construct Delaunay Point-Out meshes from `UNIPLU-HQ`, compute circumneighbor averages, and classify `UNIPLU-RAW` station-years across the 4 quality factors and hybrid majority rule (`>= 3` HQ factors).
- **Phase 3 (Parameter Optimization — `3.x`):** Tune `(P1, P2, MIT)` strictly on the calibration partition (`2014–2023`) via temporal cross-validation.
- **Phase 4 (Publication Analytics & Held-Out Validation — `4.x`):** Evaluate frozen optimal parameters once on the held-out temporal test partition (`2024–2025`), stratify by `network` (`CEMADEN` vs `Telemetria`), run Bootstrap/McNemar/Permutation tests, and export Q1/Elsevier figures to `outputs/figures/manuscript/`.

## 3. Strict Dataset & Temporal Hygiene (Two-Stage Protocol)
- **Stage 1 — Cross-Network Calibration (`2014–2023`):** Calibrate `(P1, P2, MIT)` globally and regionally across the 7 homogeneous Brazilian precipitation regions (`areas_homogeneas.shp`: `North`, `Northeast coast`, `Semiarid`, `Central`, `Southeast`, `Southeast coast`, `South`; Global fallback when `n < MIN_REGIONAL_SAMPLES = 30`) using **`UNIPLU-HQ (CEMADEN)`** as the Delaunay spatial reference mesh and **`UNIPLU-RAW (Telemetria)`** as the evaluated target, alongside 6-property ablation (`yearly_rainfall`, `rainfall_events`, `mean_rainfall_intensity`, `mean_rainfall_depth`, `mean_rainfall_duration`, `mean_dry_time`; tie -> LQ). Zero same-network leakage.
- **Stage 2 — Held-Out Multi-Network Test (`2024–2025`):** Evaluate frozen Global and Regional models (plus `3-NN` spatial baseline) once on **`2024–2025`** across **both networks (`CEMADEN` and `Telemetria`)** and all 7 regions, compared via paired McNemar's test. Never leak test years into calibration.
- **Point-Out Isolation:** Always exclude `target_code` from the `UNIPLU-HQ` triangulation vertices before computing neighbor statistics.

## 4. Physical Thresholds & Storage Standards
- Never hardcode physical thresholds; load `PHYSICAL_LIMIT_MM` (`0.2` mm), `MIN_YEAR` (`2014`), and `TARGET_NETWORKS` (`CEMADEN,Telemetria`) via `qc_voronoi.utils.env.get_settings()`.
- Persist all processed tabular artifacts as Apache Parquet (`.parquet`, Snappy compression) under `data/processed/`.

## 5. Core Operational Protocols
- **Environment Bootstrap:** Every Jupyter notebook in `notebooks/` must open with the canonical `Environment_Bootstrap` cell defined in `.agents/AGENTS.md` (`from qc_voronoi.utils.env import setup_environment`).
- **Scientific Visualization (Q1 / Elsevier):** Enforce `90 / 140 / 190 mm` column widths, Arial/Helvetica `7.5–9.5 pt`, `pdf.fonttype = 42`, no global in-plot titles (`plt.suptitle()` / single-panel `ax.set_title()`), Okabe-Ito colorblind-safe palette (`CB_PALETTE`), and triple export (`.tiff` 600 DPI LZW + vector `.pdf` + `.png` 300 DPI) via `qc_voronoi.visualization.plots`.
- **Literature Anti-Hallucination:** Never cite DOIs or papers from memory; verify via Crossref/OpenAlex and record in `docs/references/master_literature_review.txt` (35 Q1 verified papers).
- **Methodological & Visual References:** Keep `docs/planning/methodological_guide.md`, `docs/article_overview.html`, `docs/manuscript/figures/methodology_workflow.drawio`, and `docs/summary/*_summary.txt` synchronized with code changes.
- **Git & Telemetry:** Follow `.agents/rules/git_workflow.md` using sequential 4-digit verbose commits (`v0001 - <summary>`) and updating `docs/telemetry/`.
- **Dependencies:** Update `requirements.txt` and `README.md` together whenever adding a package.
