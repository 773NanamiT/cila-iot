#!/usr/bin/env python3
"""
Generate scenario indexes and catalogs from evaluation results.

Usage:
    python generate_scenario_index.py --source results/standard_evaluation/20251216_120000
"""

import argparse
import sys
from pathlib import Path

# Add project root to path
ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evaluation.analysis.indexing import (
    create_master_index,
    index_by_gold_labels,
    index_by_classification,
    write_index_csv,
    write_scenario_list_csv
)
from evaluation.utils.io import load_results_csv


def main():
    parser = argparse.ArgumentParser(description='Generate scenario indexes')
    parser.add_argument('--source', required=True, help='Source results directory')
    parser.add_argument('--output', help='Output directory (default: <source>/indexes)')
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
        output_dir = source_path / 'indexes'
    
    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"Output directory: {output_dir}")
    
    # Create master index
    print("\nCreating master index...")
    master = create_master_index(scenarios)
    master_path = output_dir / 'all_scenarios.csv'
    write_scenario_list_csv(master, master_path)
    print(f"  Master index: {master_path.name} ({len(master)} scenarios)")
    
    # Create gold label indexes
    print("\nIndexing by gold labels...")
    for ctype in ['hard', 'soft', 'cons']:
        gold_index = index_by_gold_labels(scenarios, ctype)
        out_path = output_dir / f'by_gold_{ctype}.csv'
        write_index_csv(gold_index, out_path, key_name='gold_label')
        
        v_count = len(gold_index['violation'])
        nv_count = len(gold_index['no_violation'])
        print(f"  {ctype.upper()}: {v_count} violations, {nv_count} no violations -> {out_path.name}")
    
    # Create classification indexes
    print("\nIndexing by classification...")
    for ctype in ['hard', 'soft', 'cons']:
        cls_index = index_by_classification(scenarios, ctype)
        out_path = output_dir / f'by_classification_{ctype}.csv'
        write_index_csv(cls_index, out_path, key_name='classification')
        
        counts = {k: len(v) for k, v in cls_index.items()}
        print(f"  {ctype.upper()}: TP={counts['TP']}, FP={counts['FP']}, TN={counts['TN']}, FN={counts['FN']} -> {out_path.name}")
    
    print(f"\nIndexing complete. Results in: {output_dir}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
