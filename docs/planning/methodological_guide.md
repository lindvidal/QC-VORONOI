# Methodological Guide — `QC-VORONOI`

> Consolidated from the doctoral special-studies report (*Automatic Quality Control of Subdaily Rain Gauge Data via Statistical Property Analysis Between Circumneighboring Stations*, Vidal-Barbosa & Almeida, 2025) and updated for the national **UNIPLU-HQ vs. UNIPLU-RAW** (`2014–2025`) benchmark.

---

## 1. Scientific Motivation & Problem Formulation

Subdaily tipping-bucket rain gauge (TBRG) networks suffer from recurring instrumental and transmission errors:
1. **Prolonged artificial zeros / missing bursts** while nearby stations record precipitation;
2. **Abrupt electrical/mechanical spikes** exceeding physical sub-hourly maxima (`> 40 mm` in 10 min);
3. **Funnel obstruction / clogging** producing stagnant minimum tipping-bucket pulses (`0.2 mm`, `PHYSICAL_LIMIT_MM`).

Manual double-blind visual inspection provides high-confidence quality labels (**HQ** vs. **LQ**) but does not scale across thousands of stations and multi-year archives. `QC-VORONOI` implements an unsupervised spatial **Automatic Quality Control Procedure (A-QCP)** based on **Delaunay Point-Out Triangulation** and annual rainfall-event properties.

---

## 2. Experimental Scope & Benchmark Architecture (`UNIPLU-HQ` vs. `UNIPLU-RAW`)

| Component | Dataset / Partition | Role in `QC-VORONOI` |
|---|---|---|
| **Spatial Reference & Ground Truth** | `data/raw/UNIPLU-HQ/*.zip` | **Dual role:** (1) vertices for Delaunay Point-Out meshes (always excluding `gauge_code != target_code`), and (2) binary Ground Truth by `(gauge_code, year)` (`HQ` if present in `UNIPLU-HQ`, else `LQ`). |
| **Target Evaluation Series** | `data/raw/UNIPLU-RAW/*.zip` | Unfiltered subdaily records (`HQ` + `LQ`) classified by the pipeline and scored against `UNIPLU-HQ`. |
| **Temporal & Network Scope** | `year >= 2014`, `network in {"CEMADEN", "Telemetria"}` | Controls volumetric footprint (`MIN_YEAR = 2014`) and focuses on Brazil's automatic telemetry networks. |
| **Stage 1: Calibration (`2014–2023`)** | `CALIBRATION_YEARS` (`CEMADEN HQ` → `Telemetria RAW`) | Cross-network `(P1, P2, MIT)` grid tuning and temporal CV with zero same-network leakage. |
| **Stage 2: Held-Out Test (`2024–2025`)** | `TEST_YEARS` (`CEMADEN` + `Telemetria`) | Evaluated strictly once after parameters are frozen; stratified by `ALL`, `CEMADEN`, and `Telemetria`, plus convex-hull coverage and `mean_neighbor_dist_km`. |

---

## 3. Mathematical Framework

### 3.1 Subdaily Rainfall Event Discretization (MIT)
Active rainfall records (`rain_mm >= PHYSICAL_LIMIT_MM`, default `0.2 mm`) are grouped into discrete storm events using the **Minimum Inter-event Time (MIT)**:
- Tested thresholds: $\text{MIT} \in \{30\text{ min},\; 360\text{ min (6 h)},\; 1439\text{ min (24 h)}\}$.
- Consecutive rainy intervals separated by dry gaps $\le \text{MIT}$ belong to the same event; gaps $> \text{MIT}$ close the event.
- Events with accumulated depth $< 1.0\text{ mm}$ (`MINIMUM_DEPTH_MM`) are discarded.

For each station-year and MIT, **six** annual properties are computed (`qc_voronoi.events.detection`):
1. `yearly_rainfall` — Annual accumulated precipitation ($\text{mm}$).
2. `rainfall_events` — Annual count of discrete events ($\text{dimensionless}$).
3. `mean_rainfall_intensity` — Mean event intensity ($\text{mm h}^{-1}$).
4. `mean_rainfall_depth` — Mean event depth ($\text{mm}$).
5. `mean_rainfall_duration` — Mean event duration ($\text{h}$).
6. `mean_dry_time` — Mean dry inter-event duration ($\text{h}$).

Stations are assigned to one of 7 homogeneous Brazilian precipitation regions (`areas_homogeneas.shp`: `North`, `Northeast coast`, `Semiarid`, `Central`, `Southeast`, `Southeast coast`, `South`) via `assign_hydroclimatic_regions()`. Stage 1 evaluates all 6 properties individually ($F_1$, MCC, Youden's $J$) and via subset ablation (tie $\rightarrow$ `LQ`), calibrates regional `(P1_r, P2_r, MIT_r)` and `UNIPLU-HQ` Level 1 bounds (falling back to Global if $n < 30$), and benchmarks `Delaunay Point-Out` against `3-NN (k-NN)`.

### 3.2 Level 1: Physical-Climatological Pre-Screening (`qc_voronoi.qc.temporal`)
A target station-year is immediately classified as **LQ** if it violates any Brazilian climatological/operational bound:
- $\text{yearly\_rainfall} < 300\text{ mm}$ or $> 3000\text{ mm}$ (`ANNUAL_RAIN_MIN`, `ANNUAL_RAIN_MAX`);
- $\max(\text{event depth}) > 40\text{ mm}$ (`MAX_RAIN_EVENT_MM`);
- $\text{day\_count} < 300\text{ valid days}$ (`MIN_DAY_COUNT`; `MIN_VALID_DAYS = 305` for daily completeness screening).

### 3.3 Level 2: Delaunay Point-Out Spatial Mesh (`qc_voronoi.qc.spatial`)
Given the geographic coordinates $(\text{long}, \text{lat})$ of the target station $s^* \in \text{UNIPLU-RAW}$ in year $y$:
1. Construct the reference vertex set $V_y = \text{UNIPLU-HQ}_y \setminus \{s^*\}$ (enforcing point-out self-exclusion if $s^* \in \text{UNIPLU-HQ}_y$).
2. Compute the Delaunay triangulation $\mathcal{T}(V_y)$ and locate the enclosing simplex $\Delta(s^*) = \{v_1, v_2, v_3\} \subset V_y$. For an interior target, this simplex supplies the three circumneighbors. For a target outside the convex hull of $V_y$, select the triangulated simplex whose vertex-set centroid is nearest to the target; classify it as a boundary point for reporting, but do not use an arbitrary k-NN fallback unless the Delaunay triangulation itself cannot be constructed.
3. For each of the 4 properties $X_k$, compute the circumneighbor arithmetic mean $\mu_k = \frac{1}{3}\sum_{j=1}^{3} X_k(v_j)$ and test:
   $$\text{LI}_k = P_2 \cdot \mu_k \le X_k(s^*) \le P_1 \cdot \mu_k = \text{LS}_k$$
   where $P_1 \in [1.50, 1.80]$ and $P_2 \in [0.60, 0.90]$ (`P1_VALUES`, `P2_VALUES`; pilot optimum $P_1 = 1.60$, $P_2 = 0.80$).

### 3.4 Level 3: Hybrid Majority Rule
To prevent penalizing isolated micro-climatic variations in a single property, the final prediction (`hybrid_quality`) applies majority voting across the 4 quality factors (`QUALITY_THRESHOLD = 3`):
$$\hat{y}(s^*, y) = \begin{cases} \text{HQ}, & \text{if } \sum_{k=1}^{4} \mathbb{I}(f_k = \text{HQ}) \ge 3 \\ \text{LQ}, & \text{otherwise} \end{cases}$$

---

## 4. Validation & Statistical Inference (`qc_voronoi.qc.validation`)

- **Confusion Matrix Metrics (`Positive = HQ`):** Precision, Recall, Accuracy, and $F_1$-score, evaluated overall and stratified by `network` (`CEMADEN` vs. `Telemetria`).
- **Bootstrap Confidence Intervals:** 95% empirical intervals (`n_iter = 5000`) for $F_1$, precision, recall, and accuracy.
- **McNemar's Test:** Paired comparison between the hybrid rule and single-factor baselines (e.g., `yearly_rainfall_quality` alone).
- **Permutation Test:** Non-parametric significance test against random label assignment (`n_perm = 5000`).
