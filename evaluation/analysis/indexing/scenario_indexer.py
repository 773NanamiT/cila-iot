"""Scenario indexing and cataloging utilities."""

from typing import List, Dict
from pathlib import Path
import csv


def create_master_index(scenarios: List[dict], constraint_types: List[str] = None) -> List[dict]:
    """
    Create a master index of all scenarios with their classifications.
    
    Args:
        scenarios: List of scenario dictionaries
        constraint_types: List of constraint types (default: ['hard', 'soft', 'cons'])
        
    Returns:
        List of enriched scenario dictionaries with all classifications
    """
    from evaluation.analysis.classification import classify_scenario
    
    if constraint_types is None:
        constraint_types = ['hard', 'soft', 'cons']
    
    indexed = []
    for scenario in scenarios:
        entry = dict(scenario)
        
        for ctype in constraint_types:
            cls, enriched = classify_scenario(scenario, ctype)
            entry[f'{ctype}_classification'] = cls
            entry[f'{ctype}_gold_bool'] = enriched.get(f'{ctype}_gold_bool')
            entry[f'{ctype}_pred_bool'] = enriched.get(f'{ctype}_pred_bool')
        
        indexed.append(entry)
    
    return indexed


def index_by_gold_labels(scenarios: List[dict], constraint_type: str) -> Dict[str, List[str]]:
    """
    Create index of scenario IDs grouped by gold label.
    
    Args:
        scenarios: List of scenario dictionaries
        constraint_type: 'hard', 'soft', or 'cons'
        
    Returns:
        Dictionary: {'violation': [scenario_ids], 'no_violation': [scenario_ids]}
    """
    from evaluation.analysis.classification.classifier import safe_bool
    
    gold_key = f'{constraint_type}_gold'
    
    index = {'violation': [], 'no_violation': []}
    
    for scenario in scenarios:
        sid = scenario.get('scenario_id', '')
        has_violation = safe_bool(scenario.get(gold_key))
        
        if has_violation:
            index['violation'].append(sid)
        else:
            index['no_violation'].append(sid)
    
    return index


def index_by_classification(scenarios: List[dict], constraint_type: str) -> Dict[str, List[str]]:
    """
    Create index of scenario IDs grouped by classification.
    
    Args:
        scenarios: List of scenario dictionaries
        constraint_type: 'hard', 'soft', or 'cons'
        
    Returns:
        Dictionary: {'TP': [ids], 'FP': [ids], 'TN': [ids], 'FN': [ids]}
    """
    from evaluation.analysis.classification import classify_scenario
    
    index = {'TP': [], 'FP': [], 'TN': [], 'FN': []}
    
    for scenario in scenarios:
        sid = scenario.get('scenario_id', '')
        cls, _ = classify_scenario(scenario, constraint_type)
        index[cls].append(sid)
    
    return index


def write_index_csv(index: Dict[str, List[str]], output_path: Path, key_name: str = 'category'):
    """
    Write index to CSV file.
    
    Args:
        index: Dictionary mapping categories to lists of scenario IDs
        output_path: Path to output CSV file
        key_name: Name for the category column
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([key_name, 'scenario_id', 'count'])
        
        for category, ids in sorted(index.items()):
            writer.writerow([category, ','.join(ids), len(ids)])


def write_scenario_list_csv(scenarios: List[dict], output_path: Path, fields: List[str] = None):
    """
    Write scenario list to CSV with selected fields.
    
    Args:
        scenarios: List of scenario dictionaries
        output_path: Path to output CSV file
        fields: List of field names to include (default: common fields)
    """
    if not scenarios:
        return
    
    if fields is None:
        fields = [
            'scenario_id',
            'hard_gold', 'hard_pred', 'hard_classification',
            'soft_gold', 'soft_pred', 'soft_classification',
            'cons_gold', 'cons_pred', 'cons_classification',
        ]
    
    # Filter fields that exist in scenarios
    available_fields = [f for f in fields if any(f in s for s in scenarios)]
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=available_fields, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(scenarios)


__all__ = [
    'create_master_index',
    'index_by_gold_labels',
    'index_by_classification',
    'write_index_csv',
    'write_scenario_list_csv',
]
