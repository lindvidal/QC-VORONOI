# 2. Methodology

> *[SEED DRAFT — Translated and updated for the `UNIPLU-HQ` / `UNIPLU-RAW` (`>= 2014`, `CEMADEN` & `Telemetria`) two-stage experimental protocol. See [methodology_workflow.drawio](../figures/methodology_workflow.drawio) for the editable methodology diagram.]*

The proposed method evaluates the annual quality of subdaily rain-gauge records by comparing four storm-event statistical properties of each target gauge against the arithmetic mean of its three enclosing Delaunay Point-Out circumneighbors. Three Minimum Inter-event Time (MIT) thresholds are evaluated: 30 minutes, 6 hours (360 min), and 24 hours (1,439 min).

## 2.1 Subdaily Datasets (`UNIPLU-HQ` and `UNIPLU-RAW`, $\ge$ 2014)

The dataset comprises subdaily precipitation records (10–15 min resolution) standardized in Apache Parquet archives partitioned by Brazilian state (UF) and year (`year >= 2014`), restricted to the **CEMADEN** and **Telemetria** networks:

1. **`UNIPLU-HQ` (Spatial Reference Mesh & Binary Ground Truth):** Quality-screened subset previously subjected to computational completeness filtering ($< 60$ missing days/year) and double-blind visual inspection against the five nearest neighbors. Low-quality (LQ) series were identified from three primary failure modes: (i) prolonged artificial zero runs while neighbors recorded rain; (ii) abrupt spikes $> 40\text{ mm}$ in 10 min; and (iii) stagnant minimum tipping-bucket pulses ($0.2\text{ mm}$) indicating funnel clogging. In `QC-VORONOI`, `UNIPLU-HQ` plays a dual role: supplying the Delaunay reference vertices and defining the binary ground truth per `(gauge_code, year)` pair (`HQ` if present in `UNIPLU-HQ`; `LQ` otherwise).
2. **`UNIPLU-RAW` (Evaluation Target):** Unfiltered telemetry containing both HQ and LQ stations from `CEMADEN` and `Telemetria` (`year >= 2014`), processed end-to-end by the automated pipeline and scored against `UNIPLU-HQ`.

Event discretization (for pulses $\ge \text{PHYSICAL\_LIMIT\_MM} = 0.2\text{ mm}$ and event depth $\ge 1.0\text{ mm}$) yields four annual properties per station-year and MIT:
- **Annual accumulated rainfall** (`yearly_rainfall`, mm);
- **Annual count of rainfall events** (`rainfall_events`, dimensionless);
- **Mean event rainfall intensity** (`mean_rainfall_intensity`, mm h⁻¹);
- **Mean event rainfall duration** (`mean_rainfall_duration`, h).

## 2.2 Delaunay Point-Out Triangulation

For each year $y$, a Delaunay triangulation is constructed over the geographic coordinates $(\text{long}, \text{lat})$ of the `UNIPLU-HQ` reference stations, **explicitly excluding the target station** (`gauge_code != target_code`) to prevent *self-leakage*. The enclosing simplex containing the target gauge defines its three circumneighbors, ensuring omnidirectional geometric balance without directional clustering bias. Gauges outside the convex hull of the `UNIPLU-HQ` mesh are flagged as boundary points.

## 2.3 Three-Level Classification (Physical, Spatial, and Hybrid)

1. **Level 1 (Physical-Climatological Gate):** Automatically flags a station-year as **LQ** if annual rainfall is $< 300\text{ mm}$ or $> 3000\text{ mm}$, any event spike exceeds $40\text{ mm}$, or valid days fall below $300$.
2. **Level 2 (Spatial Tolerance Bounds $P_1, P_2$):** For each property $X_k$ and circumneighbor mean $\mu_k$, upper and lower bounds are defined as $\text{LS}_k = P_1 \mu_k$ and $\text{LI}_k = P_2 \mu_k$. If $\text{LI}_k \le X_k \le \text{LS}_k$, the factor is labeled `HQ`; otherwise `LQ`.
3. **Level 3 (Hybrid Majority Rule):** A station-year is classified as `HQ` if at least three of the four spatial factors pass (`QUALITY_THRESHOLD = 3`), and `LQ` otherwise.

## 2.4 Two-Stage Temporal & Network Hygiene and Statistical Validation

To prevent both temporal leakage and *same-network leakage*, the `2014–2025` archive follows a strict two-stage protocol:
- **Stage 1 — Cross-Network Calibration (`2014–2023`):** The Delaunay reference mesh uses **exclusively `UNIPLU-HQ (CEMADEN)`** stations to evaluate **`UNIPLU-RAW (Telemetria — HQ + LQ)`** targets against the `UNIPLU-HQ (Telemetria)` binary ground truth, tuning $P_1 \in [1.50, 1.80]$, $P_2 \in [0.60, 0.90]$, and $\text{MIT} \in \{30\text{ min}, 6\text{ h}, 24\text{ h}\}$.
- **Stage 2 — Multi-Network Held-Out Test (`2024–2025`):** With $(P_1, P_2, \text{MIT})$ frozen from Stage 1, **both networks (`CEMADEN` and `Telemetria`)** are evaluated once on `2024–2025` (with point-out exclusion), reporting global (`ALL`) and stratified (`CEMADEN` vs. `Telemetria`) confusion metrics, convex-hull coverage, mean neighbor distance (`mean_neighbor_dist_km`), 5,000-iteration Bootstrap 95% confidence intervals, paired McNemar's test, and 5,000-permutation significance tests.
