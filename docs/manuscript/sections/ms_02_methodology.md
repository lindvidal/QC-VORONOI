# 2. Methodology

> *[SEED DRAFT — Translated and updated for the `UNIPLU-HQ` / `UNIPLU-RAW` (`>= 2014`, `CEMADEN` & `Telemetria`) two-stage experimental protocol. See [methodology_workflow.drawio](../figures/methodology_workflow.drawio) for the editable methodology diagram.]*

The proposed method evaluates the annual quality of subdaily rain-gauge records by comparing four storm-event statistical properties of each target gauge against the arithmetic mean of its three enclosing Delaunay Point-Out circumneighbors. Three Minimum Inter-event Time (MIT) thresholds are evaluated: 30 minutes, 6 hours (360 min), and 24 hours (1,439 min).

## 2.1 Subdaily Datasets (`UNIPLU-HQ` and `UNIPLU-RAW`, $\ge$ 2014)

The dataset comprises subdaily precipitation records (10–15 min resolution) standardized in Apache Parquet archives partitioned by Brazilian state (UF) and year (`year >= 2014`), restricted to the **CEMADEN** and **Telemetria** networks:

1. **`UNIPLU-HQ` (Spatial Reference Mesh & Binary Ground Truth):** Quality-screened subset previously subjected to computational completeness filtering ($< 60$ missing days/year) and double-blind visual inspection against the five nearest neighbors. Low-quality (LQ) series were identified from three primary failure modes: (i) prolonged artificial zero runs while neighbors recorded rain; (ii) abrupt spikes $> 40\text{ mm}$ in 10 min; and (iii) stagnant minimum tipping-bucket pulses ($0.2\text{ mm}$) indicating funnel clogging. In `QC-VORONOI`, `UNIPLU-HQ` plays a dual role: supplying the Delaunay reference vertices and defining the binary ground truth per `(gauge_code, year)` pair (`HQ` if present in `UNIPLU-HQ`; `LQ` otherwise).
2. **`UNIPLU-RAW` (Evaluation Target):** Unfiltered telemetry containing both HQ and LQ stations from `CEMADEN` and `Telemetria` (`year >= 2014`), processed end-to-end by the automated pipeline and scored against `UNIPLU-HQ`.

Event discretization (for pulses $\ge \text{PHYSICAL\_LIMIT\_MM} = 0.2\text{ mm}$ and event depth $\ge 1.0\text{ mm}$) yields **six** annual properties per station-year and MIT:
- **Annual accumulated rainfall** (`yearly_rainfall`, mm);
- **Annual count of rainfall events** (`rainfall_events`, dimensionless);
- **Mean event rainfall intensity** (`mean_rainfall_intensity`, mm h⁻¹);
- **Mean event rainfall depth** (`mean_rainfall_depth`, mm);
- **Mean event rainfall duration** (`mean_rainfall_duration`, h);
- **Mean dry inter-event duration** (`mean_dry_time`, h).

Each station is also mapped to one of seven homogeneous Brazilian precipitation regions from `areas_homogeneas.shp` (`North`, `Northeast coast`, `Semiarid`, `Central`, `Southeast`, `Southeast coast`, `South`), using nearest-polygon matching (`sjoin_nearest`) for coastal gauges.

## 2.2 Delaunay Point-Out Triangulation & 3-NN Baseline

For each year $y$, a continuous nationwide Delaunay triangulation is constructed over the geographic coordinates $(\text{long}, \text{lat})$ of the `UNIPLU-HQ` reference stations, **explicitly excluding the target station** (`gauge_code != target_code`) to prevent *self-leakage*. The enclosing simplex containing the target gauge defines its three circumneighbors, while tracking `same_region_neighbors` (`0..3`) across orographic transitions (e.g., *Serra do Mar* separating `Southeast` and `Southeast coast`). Gauges outside the convex hull of the `UNIPLU-HQ` mesh are retained as boundary points and assigned the three vertices of the simplex with the nearest vertex-set centroid. Pure 3-Nearest Neighbors (`3-NN`, Haversine distance) remains a separate baseline and is used by Delaunay Point-Out only when triangulation cannot be constructed. For spatial benchmarking, Delaunay Point-Out is directly compared against this 3-NN baseline.

## 2.3 Three-Level Classification & Regional Calibration

1. **Level 1 (Physical-Climatological Gate):** Global mode applies `[300, 3000] mm/year`; Regional mode derives per-region bounds from `UNIPLU-HQ` calibration quantiles (`[p01_r, p99_r]` with 10% margin) to accommodate hyper-humid (`North`, `Southeast coast`) and dry (`Semiarid`) regimes, alongside max spike $\le 40\text{ mm}$ and valid days $\ge 300$.
2. **Level 2 (Spatial Tolerance Bounds $P_1, P_2$):** For each active property $X_k$ and circumneighbor mean $\mu_k$, $\text{LS}_k = P_1 \mu_k$ and $\text{LI}_k = P_2 \mu_k$.
3. **Level 3 (Conservative Hybrid Vote & 6-Property Selection):** Ties resolve conservatively to `LQ` (`>= 4/6` when all 6 properties are active; `>= 3/4` for 4-property subsets). Stage 1 conducts individual ranking ($F_1$, MCC, Youden's $J$) and subset ablation (`size = 3..6`) across all 6 properties, and calibrates `(P1_r, P2_r, MIT_r)` per region with automatic Global fallback when $n < 30$.

## 2.4 Two-Stage Temporal & Network Hygiene and Statistical Validation

To prevent both temporal leakage and *same-network leakage*, the `2014–2025` archive follows a strict two-stage protocol:
- **Stage 1 — Cross-Network Calibration (`2014–2023`):** The Delaunay reference mesh uses **exclusively `UNIPLU-HQ (CEMADEN)`** stations to evaluate **`UNIPLU-RAW (Telemetria — HQ + LQ)`** targets against the `UNIPLU-HQ (Telemetria)` binary ground truth, tuning $P_1 \in [1.50, 1.80]$, $P_2 \in [0.60, 0.90]$, and $\text{MIT} \in \{30\text{ min}, 6\text{ h}, 24\text{ h}\}$.
- **Stage 2 — Multi-Network Held-Out Test (`2024–2025`):** With $(P_1, P_2, \text{MIT})$ frozen from Stage 1, **both networks (`CEMADEN` and `Telemetria`)** are evaluated once on `2024–2025` (with point-out exclusion), reporting global (`ALL`) and stratified (`CEMADEN` vs. `Telemetria`) confusion metrics, convex-hull coverage, mean neighbor distance (`mean_neighbor_dist_km`), 5,000-iteration Bootstrap 95% confidence intervals, paired McNemar's test, and 5,000-permutation significance tests.
