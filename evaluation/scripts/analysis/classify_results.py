#!/usr/bin/env python3
"""
Classify evaluation results into TP/FP/TN/FN categories.

Usage:
    python classify_results.py --source results/standard_evaluation/20251216_120000
    python classify_results.py --source results/ablation_evaluation/20251216_150000 --output analysis_outputs/ablation_evaluation/20251216_150000
"""

import argparse
import csv
import sys
from pathlib import Path

# Add project root to path
ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evaluation.analysis.classification import classify_all_scenarios
from evaluation.analysis.classification.confusion_matrix import (
    build_confusion_matrix,
    write_confusion_matrix_csv,
    format_confusion_matrix_text
)
from evaluation.analysis.indexing import write_scenario_list_csv
from evaluation.analysis.reporting import write_source_info
from evaluation.utils.io import load_results_csv


def main():
    parser = argparse.ArgumentParser(description='Classify evaluation results into TP/FP/TN/FN')
    parser.add_argument('--source', required=True, help='Source results directory (e.g., results/standard_evaluation/20251216_120000)')
    parser.add_argument('--output', help='Output directory (default: analysis_outputs/<experiment_type>/<timestamp>)')
    parser.add_argument('--combined', help='Path to combined_results.csv (default: auto-detect in source)')
    
    args = parser.parse_args()
    
    source_path = Path(args.source)
    if not source_path.exists():
        print(f"Error: Source directory not found: {source_path}")
        return 1
    
    # Find combined results CSV
    if args.combined:
        combined_csv = Path(args.combined)
    else:
        # Auto-detect
        candidates = list(source_path.glob('combined_results*.csv'))
        if not candidates:
            print(f"Error: No combined_results*.csv found in {source_path}")
            print("Specify --combined explicitly or ensure combined results exist.")
            return 1
        combined_csv = candidates[0]
        print(f"Using: {combined_csv.name}")
    
    # Load scenarios
    scenarios = load_results_csv(combined_csv)
    if not scenarios:
        print(f"Error: No scenarios loaded from {combined_csv}")
        return 1
    
    print(f"Loaded {len(scenarios)} scenarios")
    
    # Determine output directory
    if args.output:
        output_dir = Path(args.output)
    else:
        # Mirror source structure in analysis_outputs
        source_parts = source_path.parts
        if 'results' in source_parts:
            idx = source_parts.index('results')
            rel_parts = source_parts[idx+1:]
            output_dir = Path('evaluation/analysis_outputs') / Path(*rel_parts)
        else:
            output_dir = Path('evaluation/analysis_outputs') / source_path.name
    
    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"Output directory: {output_dir}")
    
    # Write source info
    cmd = ' '.join(sys.argv)
    write_source_info(str(source_path), cmd, output_dir / 'source_info.txt')
    
    # Classify scenarios
    print("\nClassifying scenarios...")
    classified = classify_all_scenarios(scenarios, ['hard', 'soft', 'cons'])
    
    # Write classification results
    classifications_dir = output_dir / 'classifications'
    classifications_dir.mkdir(exist_ok=True)
    
    for ctype in ['hard', 'soft', 'cons']:
        for cls in ['TP', 'FP', 'TN', 'FN']:
            scenarios_list = classified[ctype][cls]
            count = len(scenarios_list)
            
            if count > 0:
                out_path = classifications_dir / f'{ctype}_{cls.lower()}_scenarios.csv'
                write_scenario_list_csv(scenarios_list, out_path)
                print(f"  {ctype.upper()} {cls}: {count:3d} scenarios -> {out_path.name}")
    
    # Build and write confusion matrices
    print("\nGenerating confusion matrices...")
    confusion_dir = output_dir / 'confusion_matrices'
    confusion_dir.mkdir(exist_ok=True)
    
    for ctype in ['hard', 'soft', 'cons']:
        matrix = build_confusion_matrix(scenarios, ctype)
        csv_path = confusion_dir / f'{ctype}_matrix.csv'
        write_confusion_matrix_csv(matrix, csv_path)
        
        txt_path = confusion_dir / f'{ctype}_matrix.txt'
        text = format_confusion_matrix_text(matrix, ctype)
        txt_path.write_text(text, encoding='utf-8')
        
        print(f"  {ctype.upper()}: {csv_path.name}, {txt_path.name}")
    
    print(f"\nClassification complete. Results in: {output_dir}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
