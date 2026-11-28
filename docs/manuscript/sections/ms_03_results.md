# 3. Results

> **[PILOT BASELINE — TO BE UPDATED WITH 2014–2025 PHASE 3/4 OUTPUTS]**
> The figures and tables below preserve the 2023 CEMADEN pilot results from `20250125_Estudos_Especiais.docx`. After executing Phase 3 (`2014–2023` Stage 1) and Phase 4 (`2024–2025` Stage 2) over `UNIPLU-HQ` and `UNIPLU-RAW`, these tables will be replaced with the final outputs from `outputs/results/`.

## 3.1 Triangulation Coverage and Pilot Screening (2023)

Out of 3,440 rain gauges evaluated in the 2023 pilot, Delaunay circumneighbors were successfully identified for 3,419 stations (99.4%), with 21 boundary stations lying outside the convex hull. Across the three MIT thresholds, 10,257 property sets and 923,130 $(P_1, P_2)$ grid evaluations were computed against 9,882 historical HQ property sets per MIT.

## 3.2 Property-Level Performance and $(P_1, P_2)$ Calibration (Pilot)

**Table 1 (Pilot):** Mean performance comparison across individual properties and the hybrid majority rule over the calibration grid.

| Property | F1-score | Precision | Accuracy | Recall |
|---|---|---|---|---|
| `rainfall_event` | 0.67 | 0.56 | 0.74 | 0.86 |
| `hybrid_property` | 0.63 | 0.58 | 0.75 | 0.77 |
| `yearly_rainfall` | 0.63 | 0.55 | 0.74 | 0.77 |
| `rainfall_intensity` | 0.61 | 0.52 | 0.71 | 0.78 |
| `rainfall_duration` | 0.60 | 0.51 | 0.71 | 0.76 |

The hybrid rule achieved its best balance at $P_1 = 1.60$ and $P_2 = 0.80$, suppressing false positives while preserving recall.

**Table 2 (Pilot):** Property-level performance at calibrated $P_1 = 1.60$ and $P_2 = 0.80$.

| Property | F1-score | Precision | Accuracy | Recall |
|---|---|---|---|---|
| `rainfall_event` | 0.70 | 0.56 | 0.76 | 0.93 |
| `hybrid_property` | 0.70 | 0.59 | 0.78 | 0.85 |
| `yearly_rainfall` | 0.67 | 0.57 | 0.76 | 0.81 |
| `rainfall_intensity` | 0.65 | 0.53 | 0.73 | 0.83 |
| `rainfall_duration` | 0.64 | 0.53 | 0.73 | 0.81 |

## 3.3 MIT Sensitivity Analysis (Pilot)

**Table 3 (Pilot):** Hybrid property performance across MIT thresholds at calibrated $P_1$ and $P_2$.

| MIT | F1-score | Precision | Accuracy | Recall |
|---|---|---|---|---|
| 30 minutes | 0.71 | 0.61 | 0.79 | 0.86 |
| 6 hours | 0.70 | 0.60 | 0.78 | 0.86 |
| 24 hours | 0.68 | 0.58 | 0.77 | 0.83 |

## 3.4 Held-Out 2024–2025 Evaluation & Network Stratification *(Pending Phase 4)*
- `[PENDING PHASE 4]` Global and stratified (`ALL`, `CEMADEN`, `Telemetria`) metrics in `outputs/results/heldout_test_2024_2025_stratified_metrics.parquet`.
- `[PENDING PHASE 4]` Bootstrap 95% confidence intervals, McNemar's test (Hybrid vs. single-factor baselines), and Permutation test results.
