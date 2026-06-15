"""Compatibility shim re-exporting new exporter modules.

This module preserves the original public API but delegates implementation
to `csv_writer` and `metrics_aggregator` to keep a stable import surface.
"""
from .csv_writer import append_run_result, DEFAULT_FIELDS, ensure_dir
from .metrics_aggregator import aggregate_metrics

__all__ = ["append_run_result", "aggregate_metrics", "DEFAULT_FIELDS", "ensure_dir"]
