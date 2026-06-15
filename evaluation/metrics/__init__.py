"""
Evaluation metrics module.

Core API:
- detection_metrics: Compute metrics for constraint detection (hard/soft/cons)
- constraint_accuracy_metrics: Compute metrics for constraint judgment accuracy
- constraint_accuracy_by_category: Compute accuracy metrics grouped by ViolationType

Legacy modules (for backward compatibility):
- legacy.compute_classification_metrics: Deprecated classification metrics
- legacy.evaluator_excel: Deprecated Excel evaluation
- legacy.metrics_to_excel: Deprecated Excel export
- export.excel_utils: Excel utilities
"""

from evaluation.metrics.core import (
    compute_detection_metrics,
    compute_constraint_accuracy_metrics,
    compute_constraint_accuracy_by_category,
    compute_binary_metrics,
    load_combined,
    write_single_row_csv,
)
from evaluation.metrics.generation import generate_all_metrics

__all__ = [
    "compute_detection_metrics",
    "compute_constraint_accuracy_metrics",
    "compute_constraint_accuracy_by_category",
    "generate_all_metrics",
    "compute_binary_metrics",
    "load_combined",
    "write_single_row_csv",
]
