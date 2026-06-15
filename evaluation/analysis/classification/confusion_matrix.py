"""Confusion matrix generation and analysis."""

from typing import List, Dict
import csv
from pathlib import Path


def build_confusion_matrix(scenarios: List[dict], constraint_type: str) -> Dict[str, Dict[str, int]]:
    """
    Build a confusion matrix for a specific constraint type.
    
    Args:
        scenarios: List of scenario result dictionaries
        constraint_type: 'hard', 'soft', or 'cons'
        
    Returns:
        Nested dict representing confusion matrix:
        {'True': {'True': TP, 'False': FN}, 'False': {'True': FP, 'False': TN}}
    """
    from .classifier import safe_bool
    
    gold_key = f'{constraint_type}_gold'
    pred_key = f'{constraint_type}_pred'
    
    matrix = {
        'True': {'True': 0, 'False': 0},
        'False': {'True': 0, 'False': 0}
    }
    
    for scenario in scenarios:
        gold = safe_bool(scenario.get(gold_key))
        pred = safe_bool(scenario.get(pred_key))
        
        gold_str = 'True' if gold else 'False'
        pred_str = 'True' if pred else 'False'
        
        matrix[gold_str][pred_str] += 1
    
    return matrix


def write_confusion_matrix_csv(matrix: Dict[str, Dict[str, int]], output_path: Path):
    """
    Write confusion matrix to CSV file.
    
    Args:
        matrix: Confusion matrix from build_confusion_matrix
        output_path: Path to output CSV file
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        
        # Header
        writer.writerow(['', 'Predicted_True', 'Predicted_False'])
        
        # Rows
        writer.writerow(['Actual_True', matrix['True']['True'], matrix['True']['False']])
        writer.writerow(['Actual_False', matrix['False']['True'], matrix['False']['False']])


def format_confusion_matrix_text(matrix: Dict[str, Dict[str, int]], constraint_type: str) -> str:
    """
    Format confusion matrix as human-readable text.
    
    Args:
        matrix: Confusion matrix from build_confusion_matrix
        constraint_type: Constraint type name for display
        
    Returns:
        Formatted string
    """
    tp = matrix['True']['True']
    fn = matrix['True']['False']
    fp = matrix['False']['True']
    tn = matrix['False']['False']
    
    total = tp + fp + tn + fn
    
    text = f"""
Confusion Matrix - {constraint_type.upper()}
{'=' * 40}
                Predicted
                True    False
Actual  True    {tp:4d}    {fn:4d}
        False   {fp:4d}    {tn:4d}

TP (True Positive):  {tp:4d}  ({tp/total*100:.1f}%)
FP (False Positive): {fp:4d}  ({fp/total*100:.1f}%)
TN (True Negative):  {tn:4d}  ({tn/total*100:.1f}%)
FN (False Negative): {fn:4d}  ({fn/total*100:.1f}%)
Total:               {total:4d}
"""
    return text


__all__ = [
    'build_confusion_matrix',
    'write_confusion_matrix_csv',
    'format_confusion_matrix_text',
]
