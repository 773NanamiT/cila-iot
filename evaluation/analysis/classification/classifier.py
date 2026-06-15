"""Classifier for TP/FP/TN/FN analysis of constraint detection results."""

from typing import List, Dict, Tuple
import json


def safe_bool(val) -> bool:
    """Convert various representations to boolean."""
    if val is None:
        return False
    if isinstance(val, bool):
        return val
    s = str(val).strip()
    if not s:
        return False
    if s.lower() in ('true', '1', 'yes'):
        return True
    try:
        obj = json.loads(s)
        if isinstance(obj, dict):
            if 'conflict' in obj:
                return bool(obj.get('conflict'))
            return bool(obj)
        return bool(obj)
    except Exception:
        return False


def classify_detection(gold: bool, pred: bool) -> str:
    """
    Classify a single detection result into TP/FP/TN/FN.
    
    Args:
        gold: Ground truth label
        pred: Predicted label
        
    Returns:
        Classification string: 'TP', 'FP', 'TN', or 'FN'
    """
    if gold and pred:
        return 'TP'
    elif not gold and pred:
        return 'FP'
    elif not gold and not pred:
        return 'TN'
    else:  # gold and not pred
        return 'FN'


def classify_scenario(scenario: dict, constraint_type: str) -> Tuple[str, dict]:
    """
    Classify a scenario for a specific constraint type.
    
    Args:
        scenario: Dictionary containing scenario results
        constraint_type: 'hard', 'soft', or 'cons'
        
    Returns:
        Tuple of (classification, enriched_scenario_dict)
    """
    gold_key = f'{constraint_type}_gold'
    pred_key = f'{constraint_type}_pred'
    
    gold = safe_bool(scenario.get(gold_key))
    pred = safe_bool(scenario.get(pred_key))
    
    classification = classify_detection(gold, pred)
    
    enriched = dict(scenario)
    enriched[f'{constraint_type}_classification'] = classification
    enriched[f'{constraint_type}_gold_bool'] = gold
    enriched[f'{constraint_type}_pred_bool'] = pred
    
    return classification, enriched


def classify_all_scenarios(
    scenarios: List[dict],
    constraint_types: List[str] = None
) -> Dict[str, Dict[str, List[dict]]]:
    """
    Classify all scenarios for multiple constraint types.
    
    Args:
        scenarios: List of scenario result dictionaries
        constraint_types: List of constraint types to classify (default: ['hard', 'soft', 'cons'])
        
    Returns:
        Nested dict: {constraint_type: {classification: [scenarios]}}
        Example: {'hard': {'TP': [...], 'FP': [...], 'TN': [...], 'FN': [...]}, ...}
    """
    if constraint_types is None:
        constraint_types = ['hard', 'soft', 'cons']
    
    results = {}
    
    for ctype in constraint_types:
        results[ctype] = {'TP': [], 'FP': [], 'TN': [], 'FN': []}
        
        for scenario in scenarios:
            classification, enriched = classify_scenario(scenario, ctype)
            results[ctype][classification].append(enriched)
    
    return results


def get_classification_counts(
    scenarios: List[dict],
    constraint_type: str
) -> Dict[str, int]:
    """
    Get counts for each classification category.
    
    Args:
        scenarios: List of scenario result dictionaries
        constraint_type: 'hard', 'soft', or 'cons'
        
    Returns:
        Dictionary with counts: {'TP': n, 'FP': n, 'TN': n, 'FN': n}
    """
    counts = {'TP': 0, 'FP': 0, 'TN': 0, 'FN': 0}
    
    for scenario in scenarios:
        classification, _ = classify_scenario(scenario, constraint_type)
        counts[classification] += 1
    
    return counts


def calculate_metrics_from_counts(counts: Dict[str, int]) -> Dict[str, float]:
    """
    Calculate precision, recall, F1 from TP/FP/TN/FN counts.
    
    Args:
        counts: Dictionary with TP, FP, TN, FN counts
        
    Returns:
        Dictionary with precision, recall, f1, accuracy
    """
    tp = counts['TP']
    fp = counts['FP']
    tn = counts['TN']
    fn = counts['FN']
    
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
    accuracy = (tp + tn) / (tp + fp + tn + fn) if (tp + fp + tn + fn) > 0 else 0.0
    
    return {
        'precision': precision,
        'recall': recall,
        'f1': f1,
        'accuracy': accuracy,
        'tp': tp,
        'fp': fp,
        'tn': tn,
        'fn': fn
    }


__all__ = [
    'classify_detection',
    'classify_scenario',
    'classify_all_scenarios',
    'get_classification_counts',
    'calculate_metrics_from_counts',
    'safe_bool',
]
