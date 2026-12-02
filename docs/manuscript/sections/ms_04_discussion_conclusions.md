# 4. Discussion and Conclusions

> *[SEED DRAFT — Translated from `20250125_Estudos_Especiais.docx` (Conclusions). Expand with Stage 2 `CEMADEN` vs. `Telemetria` held-out findings and 3-part limitations after Phase 4 execution.]*

This study proposed and evaluated an automated spatial quality-control procedure (`QC-VORONOI`) for subdaily precipitation data, grounded in Delaunay Point-Out triangulation and annual storm-event statistical comparisons against a high-quality reference mesh (`UNIPLU-HQ`).

In the pilot evaluation, the hybrid majority rule (`hybrid_quality`, $\ge 3$ of 4 factors passing) achieved the best precision–recall trade-off, minimizing false positives without sacrificing true-positive detection. Multi-MIT sensitivity analysis showed that a **30-minute** MIT yielded the highest overall performance ($F_1 = 0.71$, precision $= 0.61$, accuracy $= 0.79$, recall $= 0.86$), whereas longer intervals (6 h and 24 h) slightly degraded classification by smoothing sub-hourly instrumental error signatures.

## 4.1 Implications for `CEMADEN` and `Telemetria` Networks *(To Populate from Phase 4)*
- Assess temporal generalization of Stage 1 calibrated parameters (`2014–2023`, `CEMADEN HQ -> Telemetria RAW`) on the held-out `2024–2025` multi-network test set.
- Contrast HQ/LQ separability between dense urban `CEMADEN` (10-min) gauges and sparser hydrological `Telemetria` (15-min) gauges as a function of `mean_neighbor_dist_km`.

## 4.2 Limitations (3-Part Honest Framing)
1. **Spatial Boundary Effects:** Stations outside the convex hull of the `UNIPLU-HQ` mesh lack an enclosing Delaunay triangle; they are now assigned the three vertices of the triangulated simplex with the nearest vertex-set centroid, while Haversine 3-NN remains a separate benchmark and a fallback only when triangulation cannot be constructed.
2. **Temporal Resolution Asymmetry:** Sampling-step differences between `CEMADEN` (10 min during rain) and `Telemetria` (15 min) can slightly affect short-event duration and mean intensity at `MIT = 30 min`.
3. **Reference Mesh Density Dependence:** Although point-out exclusion eliminates *self-leakage*, regions with sparse HQ coverage produce larger Delaunay triangles that are more sensitive to local orographic or convective heterogeneity.
