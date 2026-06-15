#!/usr/bin/env python3
"""
Compute constraint accuracy metrics for constraint judgment evaluation.

This module evaluates the constraint judgment accuracy:
- Are all three constraint predictions (hard/soft/cons) correct?
- We return scenario-level confusion counts and Accuracy = (TP + TN) / (TP + TN + FP + FN)

Note:
- Gold is a single target of "all constraint judgments are correct" so FP/TN are zero.
    Accuracy therefore equals TP / (TP + FN), but we expose it as Accuracy per request.
"""

from pathlib import Path
from typing import Dict, List, Optional

from evaluation.metrics.core.metrics_utils import _as_bool
from evaluation.metrics.core.scenario_classifier import (
    group_rows_by_violation_type,
    group_rows_by_violation_count,
)


def compute_constraint_accuracy_metrics(rows: List[Dict[str, str]]) -> Dict[str, float]:
    """
    Compute constraint judgment accuracy metrics.

    Evaluates whether all three constraint predictions (hard/soft/cons) are correct
    for each scenario. Outputs TP/FP/FN/TN and Accuracy = (TP + TN) / (TP + TN + FP + FN).

    Args:
        rows: List of result dictionaries from combined CSV

    Returns:
        Dictionary with keys: accuracy_tp, accuracy_fn, accuracy
    """
    hard_golds = [_as_bool(r.get("hard_gold")) for r in rows]
    hard_preds = [_as_bool(r.get("hard_pred")) for r in rows]

    soft_golds = [_as_bool(r.get("soft_gold")) for r in rows]
    soft_preds = [_as_bool(r.get("soft_pred")) for r in rows]

    cons_golds = [_as_bool(r.get("cons_gold")) for r in rows]
    cons_preds = [_as_bool(r.get("cons_pred")) for r in rows]

    # Count TP: all three predictions are correct
    tp = sum(
        (hard_golds[i] == hard_preds[i]) and
        (soft_golds[i] == soft_preds[i]) and
        (cons_golds[i] == cons_preds[i])
        for i in range(len(rows))
    )

    # FN: at least one prediction is incorrect
    fn = len(rows) - tp

    # Accuracy: TP / (TP + FN)
    total = tp + fn
    accuracy = tp / total if total > 0 else 0.0

    return {
        "accuracy_tp": tp,
        "accuracy_fn": fn,
        "accuracy": accuracy,
    }


def compute_constraint_accuracy_by_category(
    rows: List[Dict[str, str]], 
    scenarios_dir: Optional[Path] = None
) -> Dict[str, Dict[str, float]]:
    """
    Compute constraint accuracy metrics grouped by ViolationType.
    
    Args:
        rows: List of result dictionaries from combined CSV
        scenarios_dir: Directory containing scenario YAML files
                       If None, attempts to use default dataset location
        
    Returns:
        Dictionary with ViolationType as keys, each containing metrics:
        {
            "Hard": {"accuracy_tp": n, "accuracy_fn": n, "accuracy": f, "count": n},
            "Soft": {...},
            "Consistency": {...},
            "None": {...},
            "All": {...}  # Overall metrics
        }
    """
    # Default scenarios directory
    if scenarios_dir is None:
        from pathlib import Path as _P
        project_root = _P(__file__).resolve().parents[3]
        scenarios_dir = project_root / "evaluation" / "datasets" / "auto_scenarios_sets"
    
    # Group rows by ViolationType
    groups = group_rows_by_violation_type(rows, scenarios_dir)
    
    # Compute metrics for each group
    results = {}
    for violation_type, group_rows in groups.items():
        if not group_rows:
            continue
        
        metrics = compute_constraint_accuracy_metrics(group_rows)
        metrics["count"] = len(group_rows)
        results[violation_type] = metrics
    
    # Add overall metrics
    overall = compute_constraint_accuracy_metrics(rows)
    overall["count"] = len(rows)
    results["All"] = overall
    
    return results


def compute_constraint_accuracy_by_violation_count(
    rows: List[Dict[str, str]], 
    scenarios_dir: Optional[Path] = None
) -> Dict[str, Dict[str, float]]:
    """
    Compute constraint accuracy metrics grouped by number of violating constraints.
    
    Args:
        rows: List of result dictionaries from combined CSV
        scenarios_dir: Directory containing scenario files
                       If None, attempts to use default dataset location
        
    Returns:
        Dictionary with violation count as keys ("0", "1", "2", "3"), each containing:
        {
            "0": {"accuracy_tp": n, "accuracy_fn": n, "accuracy": f, "count": n},
            "1": {...},
            "2": {...},
            "3": {...},
            "All": {...}  # Overall metrics
        }
    """
    # Default scenarios directory
    if scenarios_dir is None:
        from pathlib import Path as _P
        project_root = _P(__file__).resolve().parents[3]
        scenarios_dir = project_root / "evaluation" / "evaluation_scenarios" / "auto_scenarios_sets"
    
    # Group rows by violation count
    groups = group_rows_by_violation_count(rows, scenarios_dir)
    
    # Compute metrics for each group
    results = {}
    for violation_count, group_rows in groups.items():
        if not group_rows:
            continue
        
        metrics = compute_constraint_accuracy_metrics(group_rows)
        metrics["count"] = len(group_rows)
        results[violation_count] = metrics
    
    # Add overall metrics
    overall = compute_constraint_accuracy_metrics(rows)
    overall["count"] = len(rows)
    results["All"] = overall
    
    return results


__all__ = [
    "compute_constraint_accuracy_metrics",
    "compute_constraint_accuracy_by_category",
    "compute_constraint_accuracy_by_violation_count",
]
