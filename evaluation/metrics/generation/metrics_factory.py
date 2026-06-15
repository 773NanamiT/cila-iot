#!/usr/bin/env python3
"""
Factory for generating all evaluation metrics.

Provides a unified interface to generate detection and constraint accuracy metrics
from a combined results CSV, handling file I/O and output organization.
"""

from pathlib import Path
from typing import Dict, List

from evaluation.metrics.core import (
    compute_detection_metrics,
    compute_constraint_accuracy_metrics,
    compute_constraint_accuracy_by_category,
    compute_constraint_accuracy_by_violation_count,
    load_combined,
    write_single_row_csv,
)


def generate_all_metrics(combined_path: Path, out_base: Path) -> None:
    """
    Generate all evaluation metrics from combined CSV.
    
    Produces folder structure:
    - out_base/detection/
      - hard.csv
      - soft.csv
      - cons.csv
    - out_base/constraint_accuracy/
      - constraint_accuracy.csv
      - by_violation_type/
        - Hard.csv
        - Soft.csv
        - Consistency.csv
        - None.csv
        - All.csv
      - by_violation_count/
        - 0.csv (no violations)
        - 1.csv (1 violation)
        - 2.csv (2 violations)
        - 3.csv (3 violations)
        - All.csv (overall)
    
    Args:
        combined_path: Path to combined_results_*.csv
        out_base: Base output directory for metrics
    
    Raises:
        FileNotFoundError: If combined_path does not exist
        ValueError: If combined CSV contains no rows
    """
    if not combined_path.exists():
        raise FileNotFoundError(f"Combined CSV not found: {combined_path}")
    
    rows = load_combined(combined_path)
    if not rows:
        raise ValueError(f"Combined CSV contains no rows: {combined_path}")
    
    # Generate detection metrics (hard/soft/cons)
    detection_results = compute_detection_metrics(rows)
    
    # Generate constraint accuracy metrics
    accuracy_results = compute_constraint_accuracy_metrics(rows)
    
    # Generate constraint accuracy metrics by category (ViolationType)
    accuracy_by_category = compute_constraint_accuracy_by_category(rows)
    
    # Generate constraint accuracy metrics by violation count
    accuracy_by_count = compute_constraint_accuracy_by_violation_count(rows)
    
    # Write detection metrics
    det_dir = out_base / "detection"
    write_single_row_csv(det_dir / "hard.csv", detection_results["hard"])
    write_single_row_csv(det_dir / "soft.csv", detection_results["soft"])
    write_single_row_csv(det_dir / "cons.csv", detection_results["cons"])
    
    # Write constraint accuracy metrics
    acc_dir = out_base / "constraint_accuracy"
    write_single_row_csv(acc_dir / "constraint_accuracy.csv", accuracy_results)
    
    # Write constraint accuracy metrics by ViolationType
    category_dir = acc_dir / "by_violation_type"
    for violation_type, metrics in accuracy_by_category.items():
        write_single_row_csv(category_dir / f"{violation_type}.csv", metrics)
    
    # Write constraint accuracy metrics by violation count
    count_dir = acc_dir / "by_violation_count"
    for violation_count, metrics in accuracy_by_count.items():
        write_single_row_csv(count_dir / f"{violation_count}.csv", metrics)
    
    return {
        "detection": detection_results,
        "constraint_accuracy": accuracy_results,
        "constraint_accuracy_by_category": accuracy_by_category,
        "constraint_accuracy_by_violation_count": accuracy_by_count,
    }


__all__ = ["generate_all_metrics"]
