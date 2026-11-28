# Implementation Plan: Regional Hydroclimatic Calibration & Stratification (`BRainMLI-M` 7-Region Protocol)

## Goal Description
Integrate the 7 homogeneous Brazilian rainfall regions from `BRainMLI-M` (`areas_homogeneas.shp` — separating `North`, `Southeast`, `Southeast coast`, `Northeast coast`, `Semiarid`, `Central`, and `South`) into `QC-VORONOI`:
1. Assign regions to all stations using polygon containment + `sjoin_nearest` coastal fallback.
2. Calibrate `(P1_r, P2_r, MIT_r)` and `UNIPLU-HQ` Level 1 annual rainfall bounds `[rain_min_r, rain_max_r]` per region on Stage 1 (`2014–2023`, `CEMADEN HQ -> Telemetria RAW`), with automatic Global fallback when `n < MIN_REGIONAL_SAMPLES` (`30`).
3. Keep the Delaunay mesh continuous nationwide while recording `same_region_neighbors` (`0..3`) for orographic border diagnostics.
4. Compare **Regional QC vs. Global QC** head-to-head in Stage 2 (`2024–2025` held-out) across networks and all 7 regions using McNemar's test and Bootstrap 95% CIs.
5. **Six-Variable Mathematical Selection & `parciais_lind.pptx` Insights:**
   - Evaluate all **6 rainfall-event properties** (`yearly_rainfall`, `rainfall_events`, `mean_rainfall_intensity`, `mean_rainfall_depth`, `mean_rainfall_duration`, `mean_dry_time`) individually (F1, MCC, Youden's J) and via subset ablation (top-3/4/5/6) with conservative tie-breaking (`tie -> LQ`).
   - Benchmark **Delaunay Point-Out** against **3-Nearest Neighbors (k-NN, k=3)** as piloted in `parciais_lind.pptx`.

## Verification
- `pytest -v` (all unit tests including `tests/test_regional_qc.py`)
- `pytest -v -m integration`
- `audit_docs_sync.py --compile-nbs`
