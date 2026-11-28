"""Temporal and spatial quality control and statistical validation."""

from .spatial import (
    ConfusionMatrix,
    QCResult,
    compute_confusion_matrix,
    compute_neighbor_statistics,
    evaluate_hybrid_quality,
    evaluate_quality_factor,
    evaluate_raw_against_hq,
    find_delaunay_neighbors,
    fine_tune_p1_p2,
    run_qc_delaunay,
    stratified_confusion_by_network,
)
from .temporal import check_valid_days, prefilter_station, temporal_consistency_check
from .validation import (
    bootstrap_all_metrics,
    bootstrap_ci,
    find_plateau_region,
    mcnemar_test,
    permutation_test,
    sensitivity_surface,
    split_temporal_partitions,
    temporal_cross_validation,
    temporal_cv_fine_tune,
)

__all__ = [
    "ConfusionMatrix",
    "QCResult",
    "bootstrap_all_metrics",
    "bootstrap_ci",
    "check_valid_days",
    "compute_confusion_matrix",
    "compute_neighbor_statistics",
    "evaluate_hybrid_quality",
    "evaluate_quality_factor",
    "evaluate_raw_against_hq",
    "find_delaunay_neighbors",
    "find_plateau_region",
    "fine_tune_p1_p2",
    "mcnemar_test",
    "permutation_test",
    "prefilter_station",
    "run_qc_delaunay",
    "sensitivity_surface",
    "split_temporal_partitions",
    "stratified_confusion_by_network",
    "temporal_consistency_check",
    "temporal_cross_validation",
    "temporal_cv_fine_tune",
]
