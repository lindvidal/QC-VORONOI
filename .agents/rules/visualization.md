# Rule: Scientific Visualization Protocol (Q1 / Elsevier Standards)

All figures exported by `qc_voronoi.visualization.plots` must follow Q1 publication standards:
- **Target Column Widths:** Design directly at Elsevier print widths (`90 mm` single column, `140 mm` 1.5-column, `190 mm` double column; height `<= 240 mm`).
- **No Global In-Plot Titles:** NEVER use `plt.suptitle()` or single-panel `ax.set_title()`. Multi-panel grids may use compact lowercase panel identifiers `(a)`, `(b)`, `(c)`.
- **Legend Placement:** Place legends outside the axes (`bbox_to_anchor`) or in verified open space so they never occlude data.
- **Color Palettes:** Use Okabe-Ito (`CB_PALETTE`) for categorical groups, `viridis`/`cividis` for sequential heatmaps, and `coolwarm`/`RdBu_r` for diverging biases.
- **Typography & Export Formats:** Use `Arial`/`Helvetica` (`7.5–9.5 pt`), `pdf.fonttype = 42`, explicit axis labels with physical units, and export **600 DPI RGB LZW `.tiff`**, **vector `.pdf`**, and **300 DPI `.png`** previews.
