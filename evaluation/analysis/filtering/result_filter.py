"""Result filtering and selection utilities."""

from typing import List, Dict, Callable


def filter_by_classification(
    scenarios: List[dict],
    constraint_type: str,
    classification: str
) -> List[dict]:
    """
    Filter scenarios by their TP/FP/TN/FN classification.
    
    Args:
        scenarios: List of scenario dictionaries
        constraint_type: 'hard', 'soft', or 'cons'
        classification: 'TP', 'FP', 'TN', or 'FN'
        
    Returns:
        Filtered list of scenarios
    """
    from evaluation.analysis.classification import classify_scenario
    
    filtered = []
    for scenario in scenarios:
        cls, _ = classify_scenario(scenario, constraint_type)
        if cls == classification:
            filtered.append(scenario)
    
    return filtered


def filter_by_gold(
    scenarios: List[dict],
    constraint_type: str,
    has_violation: bool
) -> List[dict]:
    """
    Filter scenarios by gold label (ground truth).
    
    Args:
        scenarios: List of scenario dictionaries
        constraint_type: 'hard', 'soft', or 'cons'
        has_violation: True for scenarios with violations, False for no violations
        
    Returns:
        Filtered list of scenarios
    """
    from evaluation.analysis.classification.classifier import safe_bool
    
    gold_key = f'{constraint_type}_gold'
    
    return [s for s in scenarios if safe_bool(s.get(gold_key)) == has_violation]


def filter_by_prediction(
    scenarios: List[dict],
    constraint_type: str,
    predicted_violation: bool
) -> List[dict]:
    """
    Filter scenarios by prediction.
    
    Args:
        scenarios: List of scenario dictionaries
        constraint_type: 'hard', 'soft', or 'cons'
        predicted_violation: True for predicted violations, False otherwise
        
    Returns:
        Filtered list of scenarios
    """
    from evaluation.analysis.classification.classifier import safe_bool
    
    pred_key = f'{constraint_type}_pred'
    
    return [s for s in scenarios if safe_bool(s.get(pred_key)) == predicted_violation]


def filter_with_adjustments(scenarios: List[dict]) -> List[dict]:
    """
    Filter scenarios that generated adjustments.
    
    Args:
        scenarios: List of scenario dictionaries
        
    Returns:
        Scenarios with adjustment_request field present and non-empty
    """
    filtered = []
    for scenario in scenarios:
        adj = scenario.get('adjustment_request', '')
        if adj and str(adj).strip():
            filtered.append(scenario)
    
    return filtered


def filter_by_custom(scenarios: List[dict], predicate: Callable[[dict], bool]) -> List[dict]:
    """
    Filter scenarios by custom predicate function.
    
    Args:
        scenarios: List of scenario dictionaries
        predicate: Function that takes a scenario dict and returns bool
        
    Returns:
        Filtered list of scenarios
    """
    return [s for s in scenarios if predicate(s)]


def filter_errors_only(scenarios: List[dict], constraint_type: str) -> List[dict]:
    """
    Filter scenarios with detection errors (FP or FN).
    
    Args:
        scenarios: List of scenario dictionaries
        constraint_type: 'hard', 'soft', or 'cons'
        
    Returns:
        Scenarios classified as FP or FN
    """
    from evaluation.analysis.classification import classify_scenario
    
    filtered = []
    for scenario in scenarios:
        cls, _ = classify_scenario(scenario, constraint_type)
        if cls in ('FP', 'FN'):
            filtered.append(scenario)
    
    return filtered


def filter_correct_only(scenarios: List[dict], constraint_type: str) -> List[dict]:
    """
    Filter scenarios with correct detection (TP or TN).
    
    Args:
        scenarios: List of scenario dictionaries
        constraint_type: 'hard', 'soft', or 'cons'
        
    Returns:
        Scenarios classified as TP or TN
    """
    from evaluation.analysis.classification import classify_scenario
    
    filtered = []
    for scenario in scenarios:
        cls, _ = classify_scenario(scenario, constraint_type)
        if cls in ('TP', 'TN'):
            filtered.append(scenario)
    
    return filtered


__all__ = [
    'filter_by_classification',
    'filter_by_gold',
    'filter_by_prediction',
    'filter_with_adjustments',
    'filter_by_custom',
    'filter_errors_only',
    'filter_correct_only',
]
