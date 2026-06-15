"""Summary report generation utilities."""

from typing import List, Dict
from pathlib import Path
from datetime import datetime
import csv


def build_classification_summary(scenarios: List[dict], constraint_types: List[str] = None) -> Dict:
    """
    Build summary statistics for all constraint types.
    
    Args:
        scenarios: List of scenario dictionaries
        constraint_types: List of constraint types (default: ['hard', 'soft', 'cons'])
        
    Returns:
        Dictionary with summary statistics
    """
    from evaluation.analysis.classification import get_classification_counts, calculate_metrics_from_counts
    
    if constraint_types is None:
        constraint_types = ['hard', 'soft', 'cons']
    
    summary = {
        'total_scenarios': len(scenarios),
        'by_constraint': {}
    }
    
    for ctype in constraint_types:
        counts = get_classification_counts(scenarios, ctype)
        metrics = calculate_metrics_from_counts(counts)
        
        summary['by_constraint'][ctype] = {
            'counts': counts,
            'metrics': metrics
        }
    
    return summary


def format_summary_text(summary: Dict) -> str:
    """
    Format summary dictionary as human-readable text.
    
    Args:
        summary: Summary dictionary from build_classification_summary
        
    Returns:
        Formatted text string
    """
    total = summary['total_scenarios']
    
    lines = [
        "=" * 60,
        "EVALUATION RESULTS SUMMARY",
        "=" * 60,
        f"Total Scenarios: {total}",
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        ""
    ]
    
    for ctype, data in summary['by_constraint'].items():
        counts = data['counts']
        metrics = data['metrics']
        
        lines.extend([
            "-" * 60,
            f"{ctype.upper()} Constraint Detection",
            "-" * 60,
            f"  TP (True Positive):  {counts['TP']:4d}  ({counts['TP']/total*100:5.1f}%)",
            f"  FP (False Positive): {counts['FP']:4d}  ({counts['FP']/total*100:5.1f}%)",
            f"  TN (True Negative):  {counts['TN']:4d}  ({counts['TN']/total*100:5.1f}%)",
            f"  FN (False Negative): {counts['FN']:4d}  ({counts['FN']/total*100:5.1f}%)",
            "",
            f"  Precision: {metrics['precision']:.3f}",
            f"  Recall:    {metrics['recall']:.3f}",
            f"  F1 Score:  {metrics['f1']:.3f}",
            f"  Accuracy:  {metrics['accuracy']:.3f}",
            ""
        ])
    
    lines.append("=" * 60)
    
    return '\n'.join(lines)


def write_summary_csv(summary: Dict, output_path: Path):
    """
    Write summary statistics to CSV file.
    
    Args:
        summary: Summary dictionary from build_classification_summary
        output_path: Path to output CSV file
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        
        # Header
        writer.writerow([
            'constraint_type',
            'TP', 'FP', 'TN', 'FN',
            'precision', 'recall', 'f1', 'accuracy'
        ])
        
        # Data rows
        for ctype, data in summary['by_constraint'].items():
            counts = data['counts']
            metrics = data['metrics']
            
            writer.writerow([
                ctype,
                counts['TP'], counts['FP'], counts['TN'], counts['FN'],
                f"{metrics['precision']:.3f}",
                f"{metrics['recall']:.3f}",
                f"{metrics['f1']:.3f}",
                f"{metrics['accuracy']:.3f}"
            ])


def write_summary_text(summary: Dict, output_path: Path):
    """
    Write formatted summary text to file.
    
    Args:
        summary: Summary dictionary from build_classification_summary
        output_path: Path to output text file
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    text = format_summary_text(summary)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(text)


def write_source_info(source_path: str, command: str, output_path: Path):
    """
    Write source information file for traceability.
    
    Args:
        source_path: Path to source results directory
        command: Command used to generate the analysis
        output_path: Path to output source_info.txt
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(f"Source: {source_path}\n")
        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Command: {command}\n")


__all__ = [
    'build_classification_summary',
    'format_summary_text',
    'write_summary_csv',
    'write_summary_text',
    'write_source_info',
]
