"""Classification module for TP/FP/TN/FN analysis of evaluation results."""

from .classifier import (
    classify_detection,
    classify_scenario,
    classify_all_scenarios,
    get_classification_counts,
    calculate_metrics_from_counts,
)
from .confusion_matrix import (
    build_confusion_matrix,
    write_confusion_matrix_csv,
    format_confusion_matrix_text,
)

__all__ = [
    'classify_detection',
    'classify_scenario',
    'classify_all_scenarios',
    'get_classification_counts',
    'calculate_metrics_from_counts',
    'build_confusion_matrix',
    'write_confusion_matrix_csv',
    'format_confusion_matrix_text',
]
