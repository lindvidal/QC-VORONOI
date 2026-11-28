# Implementation Plan: Two-Stage Experimental Protocol (Cross-Network Calibration + Multi-Network Held-Out)

## Goal Description
Upgrade the experimental design of [QC-VORONOI](file:///d:/Projetos/QC-VORONOI) to eliminate any risk of *same-network leakage* during $(P_1, P_2, \text{MIT})$ calibration and quantify both cross-network and multi-network spatial generalization:

1. **Stage 1 — Cross-Network Calibration (`2014–2023`):**
   - **Spatial Reference Mesh (Delaunay):** exclusively `UNIPLU-HQ (CEMADEN)`.
   - **Evaluated Targets:** exclusively `UNIPLU-RAW (Telemetria — HQ + LQ)`, scored against the `UNIPLU-HQ (Telemetria)` binary ground truth.
2. **Stage 2 — Multi-Network Held-Out Evaluation (`2024–2025`):**
   - With $(P_1, P_2, \text{MIT})$ frozen from Stage 1, evaluate **both networks (`CEMADEN` and `Telemetria`)** in `UNIPLU-RAW (2024–2025)` against `UNIPLU-HQ` (with point-out exclusion `gauge_code != target_code`), reporting global (`ALL`) and stratified (`CEMADEN` vs. `Telemetria`) metrics.
3. **Geometric Diagnostics:**
   - Compute **convex-hull coverage** and **mean neighbor distance (`mean_neighbor_dist_km`)** to analyze cross-network performance decay with station spacing.

## Implemented Changes
1. **Configuration & Environment:** Added `CALIBRATION_REF_NETWORKS`, `CALIBRATION_TARGET_NETWORKS`, `TEST_REF_NETWORKS`, and `TEST_TARGET_NETWORKS` to `.env.example`, `src/qc_voronoi/utils/env.py`, and `src/qc_voronoi/config.py`.
2. **Spatial Core (`src/qc_voronoi/qc/spatial.py`):** Added `haversine_km()`, `mean_neighbor_dist_km`, and `ref_networks`/`target_networks` filters in `fine_tune_p1_p2()` and `evaluate_raw_against_hq()`.
3. **Notebooks (`2.1`, `3.1`, `3.2`, `4.1`):** Applied Stage 1 cross-network calibration (`2014–2023`) and Stage 2 multi-network held-out evaluation (`2024–2025`).
4. **Tests (`tests/test_uniplu_hq_evaluation.py`):** Added unit tests for Stage 1 segregation, `mean_neighbor_dist_km`, and Stage 2 stratification.
