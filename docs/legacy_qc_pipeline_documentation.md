# Technical Documentation: Legacy Quality Control Pipeline (Old Reference)

This document summarizes the legacy **Automatic Quality Control Procedure (A-QCP)** archived under [`experiments/archive/old_reference/`](file:///d:/Projetos/QC-VORONOI/experiments/archive/old_reference), based on the UFPB doctoral special-studies report (Vidal-Barbosa & Almeida, 2025).

## 1. Scientific Context
Automatic tipping-bucket rain gauges (TBRGs) in networks such as CEMADEN and Telemetria-ANA are prone to:
1. **Funnel clogging:** continuous stagnant minimum pulses (`0.2 mm`) or false dry runs while neighbors record storms.
2. **Electrical/mechanical spikes:** spurious pulses exceeding physical sub-hourly maxima (`> 40 mm` in 10 min).
3. **Transmission/battery outages:** extended missing-day gaps.

## 2. Legacy Data Sources
- **Subdaily series:** `1 - Organized data/{state}_{year}.h5` (`table_data`)
- **Station metadata:** `table_info` (`lat`, `long`, `elevation`, `city`, `network`)
- **Pre-computed event CSVs:** `Main_results_rainfall_events_1mm_{year}.csv`
- **Visual Ground Truth:** `Estacoes_Alta_Qualidade_da_Analise_Visual.xlsx`

## 3. Legacy 3-Level Pipeline
1. **Event Discretization:** MIT thresholds of `30 min`, `360 min` (6 h), and `1439 min` (24 h); minimum event depth `1.0 mm`.
2. **Delaunay Point-Out Triangulation:** Excludes the target gauge from the coordinate mesh and extracts the 3 vertices of the enclosing simplex.
3. **Decision Rules:**
   - **Level 1:** `valid_days >= 300`, `300 <= yearly_rainfall <= 3000 mm`, `max_event <= 40 mm`.
   - **Level 2:** `P2 * neighbor_mean <= target <= P1 * neighbor_mean` across 4 properties.
   - **Level 3:** Hybrid majority vote (`>= 3` HQ factors).
   - **Pilot Optimum:** `P1 = 1.60`, `P2 = 0.80`, `MIT = 30 min` (`F1 = 0.71`, `Accuracy = 0.79`, `Recall = 0.86`).

## 4. Evolution to Modern `QC-VORONOI`
All legacy HDF5/CSV/OneDrive dependencies were replaced by a reproducible 4-phase Apache Parquet pipeline (`src/qc_voronoi/` + `notebooks/`) using `UNIPLU-HQ` and `UNIPLU-RAW` (`year >= 2014`, `CEMADEN` & `Telemetria`) with strict two-stage temporal/network hygiene (`2014–2023` calibration vs. `2024–2025` held-out test).
