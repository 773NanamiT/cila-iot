#!/usr/bin/env python3
"""
Compute detection metrics for hard/soft/cons constraint predictions.

This module evaluates how well the system detects constraint violations:
- hard: Hard constraint violations
- soft: Soft constraint violations
- cons: Consistency constraint violations

Each produces metrics: tp, fp, fn, tn, precision, recall, f1
"""

from typing import Dict, List

from evaluation.metrics.core.metrics_utils import _as_bool, compute_binary_metrics


def compute_detection_metrics(rows: List[Dict[str, str]]) -> Dict[str, Dict]:
    """
    Compute detection metrics for hard/soft/cons constraint predictions.
    
    Args:
        rows: List of result dictionaries from combined CSV
    
    Returns:
        Dictionary with keys 'hard', 'soft', 'cons', each containing metrics dict
    """
    hard_golds = [_as_bool(r.get("hard_gold")) for r in rows]
    hard_preds = [_as_bool(r.get("hard_pred")) for r in rows]

    soft_golds = [_as_bool(r.get("soft_gold")) for r in rows]
    soft_preds = [_as_bool(r.get("soft_pred")) for r in rows]

    cons_golds = [_as_bool(r.get("cons_gold")) for r in rows]
    cons_preds = [_as_bool(r.get("cons_pred")) for r in rows]

    hard_metrics = compute_binary_metrics(hard_golds, hard_preds, "hard")
    soft_metrics = compute_binary_metrics(soft_golds, soft_preds, "soft")
    cons_metrics = compute_binary_metrics(cons_golds, cons_preds, "cons")

    return {
        "hard": hard_metrics,
        "soft": soft_metrics,
        "cons": cons_metrics,
    }


__all__ = ["compute_detection_metrics"]
