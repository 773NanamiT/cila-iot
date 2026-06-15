"""Filtering module for selecting and extracting specific evaluation results."""

from .result_filter import (
    filter_by_classification,
    filter_by_gold,
    filter_by_prediction,
    filter_with_adjustments,
    filter_by_custom,
    filter_errors_only,
    filter_correct_only,
)

__all__ = [
    'filter_by_classification',
    'filter_by_gold',
    'filter_by_prediction',
    'filter_with_adjustments',
    'filter_by_custom',
    'filter_errors_only',
    'filter_correct_only',
]
