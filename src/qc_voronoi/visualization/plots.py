"""Q1 / Elsevier publication-standard plotting helpers for QC-VORONOI."""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Tuple

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from ..config import FIGURE_DPI, FIGURE_DPI_TIFF, FIGURES_DIR

MM_TO_INCH = 1.0 / 25.4
WIDTH_SINGLE_MM = 90.0
WIDTH_ONE_HALF_MM = 140.0
WIDTH_DOUBLE_MM = 190.0

# Okabe-Ito colorblind-safe palette
CB_PALETTE = [
    "#0072B2",  # blue
    "#E69F00",  # orange
    "#009E73",  # green
    "#CC79A7",  # pink
    "#56B4E9",  # sky blue
    "#D55E00",  # vermillion
    "#F0E442",  # yellow
    "#999999",  # grey
    "#000000",  # black
]


def apply_q1_style() -> None:
    """Configure Matplotlib rcParams according to Elsevier Q1 standards."""
    plt.style.use("seaborn-v0_8-whitegrid")
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
            "font.size": 8.5,
            "axes.labelsize": 8.5,
            "axes.titlesize": 8.5,
            "xtick.labelsize": 7.5,
            "ytick.labelsize": 7.5,
            "legend.fontsize": 7.5,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "axes.prop_cycle": plt.cycler(color=CB_PALETTE),
            "axes.grid": True,
            "grid.alpha": 0.3,
            "savefig.bbox": "tight",
        }
    )


def save_q1_figure(
    fig: plt.Figure,
    filename: str,
    out_dir: Optional[Path] = None,
    export_tiff: bool = True,
    export_pdf: bool = True,
    export_png: bool = True,
) -> List[Path]:
    """Export figure in 600 DPI LZW TIFF, vector PDF, and 300 DPI PNG preview."""
    target_dir = Path(out_dir) if out_dir is not None else FIGURES_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    stem = Path(filename).stem
    saved: List[Path] = []

    if export_tiff:
        p = target_dir / f"{stem}.tiff"
        fig.savefig(p, dpi=FIGURE_DPI_TIFF, format="tiff", pil_kwargs={"compression": "tiff_lzw"}, bbox_inches="tight")
        saved.append(p)
    if export_pdf:
        p = target_dir / f"{stem}.pdf"
        fig.savefig(p, format="pdf", bbox_inches="tight")
        saved.append(p)
    if export_png:
        p = target_dir / f"{stem}.png"
        fig.savefig(p, dpi=FIGURE_DPI, format="png", bbox_inches="tight")
        saved.append(p)
    return saved


def plot_annual_rainfall_histogram(
    df_events: pd.DataFrame,
    mit_minutes: int = 30,
    bins: int = 50,
    save: bool = True,
    filename: str = "annual_rainfall_distribution",
) -> plt.Figure:
    """Plot annual rainfall distribution without global in-plot titles."""
    apply_q1_style()
    df = df_events[df_events["mit_minutes"] == mit_minutes].copy()
    fig, ax = plt.subplots(figsize=(WIDTH_SINGLE_MM * MM_TO_INCH, 75 * MM_TO_INCH))
    ax.hist(df["yearly_rainfall"], bins=bins, color=CB_PALETTE[0], edgecolor="black", alpha=0.8)
    ax.set_xlabel("Annual rainfall (mm)")
    ax.set_ylabel("Station-years (count)")
    if save:
        save_q1_figure(fig, filename)
    return fig


def plot_event_properties_boxplot(
    df_events: pd.DataFrame,
    mit_minutes: int = 30,
    save: bool = True,
    filename: str = "event_properties_boxplot",
) -> plt.Figure:
    """Plot 2x2 multi-panel boxplots with compact (a)-(d) panel identifiers."""
    apply_q1_style()
    df = df_events[df_events["mit_minutes"] == mit_minutes].copy()
    props = ["mean_rainfall_depth", "mean_rainfall_duration", "mean_rainfall_intensity", "mean_dry_time"]
    labels = ["Mean depth (mm)", "Mean duration (h)", "Mean intensity (mm/h)", "Mean dry time (h)"]
    panel_ids = ["(a)", "(b)", "(c)", "(d)"]
    fig, axes = plt.subplots(2, 2, figsize=(WIDTH_DOUBLE_MM * MM_TO_INCH, 130 * MM_TO_INCH))
    for i, (ax, prop, label, pid) in enumerate(zip(axes.flatten(), props, labels, panel_ids)):
        ax.boxplot(df[prop].dropna(), vert=True, patch_artist=True, boxprops={"facecolor": CB_PALETTE[i]})
        ax.set_ylabel(label)
        ax.set_title(pid, loc="left", fontweight="bold")
    fig.tight_layout()
    if save:
        save_q1_figure(fig, filename)
    return fig


def plot_qc_f1_heatmap(
    df_results: pd.DataFrame,
    mit_minutes: int,
    save: bool = True,
    filename: Optional[str] = None,
) -> plt.Figure:
    """Plot sequential F1-score heatmap across (p1, p2) tolerance grid."""
    apply_q1_style()
    if filename is None:
        filename = f"f1_heatmap_mit{mit_minutes}"
    if df_results.empty:
        fig, ax = plt.subplots(figsize=(WIDTH_SINGLE_MM * MM_TO_INCH, 75 * MM_TO_INCH))
        ax.text(0.5, 0.5, "No data", ha="center", va="center")
        return fig

    pivot = df_results.pivot_table(index="p2", columns="p1", values="f1", aggfunc="mean")
    fig, ax = plt.subplots(figsize=(WIDTH_ONE_HALF_MM * MM_TO_INCH, 110 * MM_TO_INCH))
    im = ax.imshow(pivot.values, cmap="viridis", aspect="auto", origin="lower")
    ax.set_xticks(range(len(pivot.columns)))
    ax.set_xticklabels([f"{c:.2f}" for c in pivot.columns])
    ax.set_yticks(range(len(pivot.index)))
    ax.set_yticklabels([f"{r:.2f}" for r in pivot.index])
    ax.set_xlabel("Upper tolerance factor $p_1$ (dimensionless)")
    ax.set_ylabel("Lower tolerance factor $p_2$ (dimensionless)")
    mean_val = float(np.nanmean(pivot.values))
    for i in range(len(pivot.index)):
        for j in range(len(pivot.columns)):
            val = pivot.values[i, j]
            color = "white" if val < mean_val else "black"
            ax.text(j, i, f"{val:.3f}", ha="center", va="center", color=color, fontsize=7.5)
    plt.colorbar(im, ax=ax, label="F1-score")
    fig.tight_layout()
    if save:
        save_q1_figure(fig, filename)
    return fig


def plot_confusion_matrix(
    cm_values: Tuple[int, int, int, int],
    save: bool = True,
    filename: str = "confusion_matrix",
) -> plt.Figure:
    """Plot 2x2 HQ/LQ confusion matrix."""
    apply_q1_style()
    tp, fp, tn, fn = cm_values
    matrix = np.array([[tp, fp], [fn, tn]])
    fig, ax = plt.subplots(figsize=(WIDTH_SINGLE_MM * MM_TO_INCH, 80 * MM_TO_INCH))
    im = ax.imshow(matrix, cmap="Blues", aspect="equal")
    for i in range(2):
        for j in range(2):
            ax.text(j, i, f"{matrix[i, j]}", ha="center", va="center", fontsize=10, fontweight="bold")
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["Predicted HQ", "Predicted LQ"])
    ax.set_yticks([0, 1])
    ax.set_yticklabels(["True HQ", "True LQ"])
    plt.colorbar(im, ax=ax, label="Station-years")
    fig.tight_layout()
    if save:
        save_q1_figure(fig, filename)
    return fig


def plot_mit_comparison(
    df_events: pd.DataFrame,
    save: bool = True,
    filename: str = "mit_comparison",
) -> plt.Figure:
    """Compare event property distributions across MIT thresholds with external legend."""
    apply_q1_style()
    fig, axes = plt.subplots(2, 2, figsize=(WIDTH_DOUBLE_MM * MM_TO_INCH, 130 * MM_TO_INCH))
    props = [
        ("yearly_rainfall", "Annual rainfall (mm)"),
        ("rainfall_events", "Annual events (count)"),
        ("mean_rainfall_intensity", "Mean intensity (mm/h)"),
        ("mean_rainfall_duration", "Mean duration (h)"),
    ]
    panel_ids = ["(a)", "(b)", "(c)", "(d)"]
    mits = sorted(df_events["mit_minutes"].unique())
    for ax, (prop, xlabel), pid in zip(axes.flatten(), props, panel_ids):
        for idx, mit in enumerate(mits):
            data = df_events[df_events["mit_minutes"] == mit][prop].dropna()
            ax.hist(data, bins=30, alpha=0.55, color=CB_PALETTE[idx % len(CB_PALETTE)], label=f"MIT = {mit} min", edgecolor="black")
        ax.set_xlabel(xlabel)
        ax.set_ylabel("Frequency")
        ax.set_title(pid, loc="left", fontweight="bold")
    handles, labels = axes.flatten()[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 1.03), ncol=len(mits), frameon=False)
    fig.tight_layout()
    if save:
        save_q1_figure(fig, filename)
    return fig


def plot_station_map(
    gauge_info: pd.DataFrame,
    quality_labels: Optional[pd.DataFrame] = None,
    save: bool = True,
    filename: str = "station_map",
) -> plt.Figure:
    """Plot spatial distribution of HQ/LQ gauges using Okabe-Ito colors."""
    apply_q1_style()
    fig, ax = plt.subplots(figsize=(WIDTH_ONE_HALF_MM * MM_TO_INCH, 125 * MM_TO_INCH))
    if quality_labels is not None:
        label_col = "true_quality" if "true_quality" in quality_labels.columns else "quality"
        merged = gauge_info.merge(quality_labels, on="gauge_code", how="left")
        hq = merged[merged[label_col] == "HQ"]
        lq = merged[merged[label_col] == "LQ"]
        unk = merged[merged[label_col].isna()]
        if not hq.empty:
            ax.scatter(hq["long"], hq["lat"], c=CB_PALETTE[2], s=14, alpha=0.7, label="HQ (UNIPLU-HQ)", edgecolors="black", linewidth=0.25)
        if not lq.empty:
            ax.scatter(lq["long"], lq["lat"], c=CB_PALETTE[5], s=14, alpha=0.7, label="LQ", edgecolors="black", linewidth=0.25)
        if not unk.empty:
            ax.scatter(unk["long"], unk["lat"], c=CB_PALETTE[7], s=8, alpha=0.4, label="Unlabeled")
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.08), ncol=3, frameon=False)
    else:
        ax.scatter(gauge_info["long"], gauge_info["lat"], c=CB_PALETTE[0], s=10, alpha=0.6)
    ax.set_xlabel("Longitude (deg)")
    ax.set_ylabel("Latitude (deg)")
    fig.tight_layout()
    if save:
        save_q1_figure(fig, filename)
    return fig


def plot_f1_curve(
    df_results: pd.DataFrame,
    p1_values: List[float],
    p2_values: List[float],
    mit: int,
    save: bool = True,
    filename: Optional[str] = None,
) -> plt.Figure:
    """Plot F1-score sensitivity curves across ``p2`` for each ``p1``."""
    apply_q1_style()
    _ = p2_values
    if filename is None:
        filename = f"f1_curve_mit{mit}"
    fig, ax = plt.subplots(figsize=(WIDTH_ONE_HALF_MM * MM_TO_INCH, 95 * MM_TO_INCH))
    for idx, p1 in enumerate(p1_values):
        subset = df_results[df_results["p1"] == p1]
        ax.plot(subset["p2"], subset["f1"], marker="o", markersize=4, color=CB_PALETTE[idx % len(CB_PALETTE)], label=f"$p_1$ = {p1:.2f}")
    ax.set_xlabel("Lower tolerance factor $p_2$ (dimensionless)")
    ax.set_ylabel("F1-score")
    ax.legend(bbox_to_anchor=(1.02, 1.0), loc="upper left", frameon=False)
    if not df_results.empty:
        best = df_results.loc[df_results["f1"].idxmax()]
        ax.annotate(
            f"Optimum: $p_1$={best['p1']:.2f}, $p_2$={best['p2']:.2f} (F1={best['f1']:.3f})",
            xy=(best["p2"], best["f1"]),
            xytext=(best["p2"] + 0.03, max(0.0, best["f1"] - 0.06)),
            arrowprops={"arrowstyle": "->", "color": CB_PALETTE[5]},
            fontsize=7.5,
            color=CB_PALETTE[5],
        )
    fig.tight_layout()
    if save:
        save_q1_figure(fig, filename)
    return fig
