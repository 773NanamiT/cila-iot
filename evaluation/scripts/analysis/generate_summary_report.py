#!/usr/bin/env python3
"""
Generate comprehensive summary report from evaluation results.

Usage:
    python generate_summary_report.py --source results/standard_evaluation/20251216_120000
"""

import argparse
import sys
from pathlib import Path

# Add project root to path
ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evaluation.analysis.reporting import (
    build_classification_summary,
    write_summary_csv,
    write_summary_text
)
from evaluation.utils.io import load_results_csv


def main():
    parser = argparse.ArgumentParser(description='Generate summary report')
    parser.add_argument('--source', required=True, help='Source results directory')
    parser.add_argument('--output', help='Output directory (default: <source>/summaries)')
    parser.add_argument('--combined', help='Path to combined_results.csv')
    
    args = parser.parse_args()
    
    source_path = Path(args.source)
    if not source_path.exists():
        print(f"Error: Source directory not found: {source_path}")
        return 1
    
    # Find combined results
    if args.combined:
        combined_csv = Path(args.combined)
    else:
        candidates = list(source_path.glob('combined_results*.csv'))
        if not candidates:
            print(f"Error: No combined_results*.csv found in {source_path}")
            return 1
        combined_csv = candidates[0]
        print(f"Using: {combined_csv.name}")
    
    # Load scenarios
    scenarios = load_results_csv(combined_csv)
    if not scenarios:
        print(f"Error: No scenarios loaded")
        return 1
    
    print(f"Loaded {len(scenarios)} scenarios")
    
    # Determine output directory
    if args.output:
        output_dir = Path(args.output)
    else:
        output_dir = source_path / 'summaries'
    
    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"Output directory: {output_dir}")
    
    # Build summary
    print("\nBuilding summary...")
    summary = build_classification_summary(scenarios)
    
    # Write CSV
    csv_path = output_dir / 'metrics_by_constraint.csv'
    write_summary_csv(summary, csv_path)
    print(f"  CSV: {csv_path.name}")
    
    # Write text
    txt_path = output_dir / 'overall_summary.txt'
    write_summary_text(summary, txt_path)
    print(f"  Text: {txt_path.name}")
    
    # Print to console
    print("\n" + "=" * 60)
    with open(txt_path, 'r', encoding='utf-8') as f:
        print(f.read())
    
    print(f"Summary complete. Results in: {output_dir}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
