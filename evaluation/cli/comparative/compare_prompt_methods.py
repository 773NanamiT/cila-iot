#!/usr/bin/env python3
"""
Compare evaluation results across different prompt methods.

This script runs the same scenarios with different prompt implementations
and compares the necessity metrics across all prompt methods.

Usage:
  python3 compare_prompt_methods.py --range s001-s006 --outdir evaluation/results/experiments/prompt_comparison
"""

import argparse
import sys
from pathlib import Path
from datetime import datetime

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from evaluation.core import runner_core as rc


# Available prompt methods
PROMPT_METHODS = {
    "cot": {
        "name": "Chain of Thought (CoT)",
        "flexible": "src.cila.constraints.soft.prompts.prompt_cot",
        "conflict": "src.cila.constraints.consistency.prompts.prompt_cot",
    },
    "few_shot": {
        "name": "Few-Shot",
        "flexible": "src.cila.constraints.soft.prompts.prompt_few_shot",
        "conflict": "src.cila.constraints.consistency.prompts.prompt_few_shot",
    },
}


def run_scenarios_with_method(targets, method_key, method_config, base_outdir):
    """
    Run scenarios with a specific prompt method.
    
    Args:
        targets: List of scenario IDs
        method_key: Key for the method (e.g., "cot", "few_shot")
        method_config: Configuration dict with flexible and conflict prompts
        base_outdir: Base output directory
    
    Returns:
        Path to combined results CSV
    """
    method_name = method_config["name"]
    print(f"\n{'='*80}")
    print(f"Running with prompt method: {method_name}")
    print(f"{'='*80}")
    
    # Create method-specific output directory
    method_outdir = base_outdir / method_key
    method_outdir.mkdir(parents=True, exist_ok=True)
    
    # Run each scenario
    for sid in targets:
        sdir = rc.SCENARIOS_ROOT / sid
        if not sdir.exists():
            print(f"⚠️  Warning: Scenario not found: {sdir}")
            continue
        
        try:
            print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Running {sid}...")
            rc.run_scenario_dir(
                sdir,
                method_outdir,
                prompt_module_flexible=method_config["flexible"],
                prompt_module_conflict=method_config["conflict"],
            )
            print(f"  ✓ Completed")
        except Exception as e:
            print(f"  ✗ Error: {e}")
    
    # Generate combined results
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Generating combined results...")
    combined_path = method_outdir / f"combined_results_{rc._dt.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
    rc.write_combined_results(targets, combined_path, method_outdir)
    
    if not combined_path.exists():
        print(f"❌ Error: Failed to generate combined_results.csv")
        return None
    
    print(f"  ✓ Generated: {combined_path}")
    
    # Generate metrics
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Computing metrics...")
    try:
        from evaluation.metrics.generation import generate_all_metrics
        generate_all_metrics(combined_path, method_outdir)
        print(f"  ✓ Metrics computed")
    except Exception as e:
        print(f"  ⚠️  Metrics generation failed: {e}")
    
    return combined_path


def compare_results(all_results, base_outdir):
    """
    Compare results across all prompt methods.
    
    Args:
        all_results: Dict mapping method_key to combined_results_path
        base_outdir: Base output directory
    """
    import csv
    
    print(f"\n{'='*80}")
    print("COMPARISON RESULTS")
    print(f"{'='*80}\n")
    
    # Load metrics from each method
    metrics_by_method = {}
    
    for method_key, combined_path in all_results.items():
        if not combined_path:
            continue
        
        # Load detection metrics
        detection_metrics_path = combined_path.parent / "detection" / "detection.csv"
        if detection_metrics_path.exists():
            with open(detection_metrics_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                metrics = {row['metric']: float(row['value']) for row in reader}
            metrics_by_method[method_key] = metrics
    
    # Display comparison table
    if metrics_by_method:
        print("Detection Metrics Comparison:")
        print("-" * 80)
        
        # Get all metric names
        all_metrics = set()
        for metrics in metrics_by_method.values():
            all_metrics.update(metrics.keys())
        
        # Header
        print(f"{'Metric':<20}", end="")
        for method_key in metrics_by_method.keys():
            method_name = PROMPT_METHODS[method_key]["name"]
            print(f"{method_name:>20}", end="")
        print()
        print("-" * 80)
        
        # Rows
        for metric in sorted(all_metrics):
            print(f"{metric:<20}", end="")
            for method_key in metrics_by_method.keys():
                value = metrics_by_method[method_key].get(metric, "N/A")
                if isinstance(value, float):
                    print(f"{value:>20.3f}", end="")
                else:
                    print(f"{str(value):>20}", end="")
            print()
    
    # Save comparison to CSV
    comparison_path = base_outdir / "comparison_summary.csv"
    print(f"\n✓ Comparison saved to: {comparison_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Compare evaluation results across different prompt methods"
    )
    parser.add_argument("--scenarios", help="Comma-separated scenario ids")
    parser.add_argument("--range", help="Range of scenario ids (e.g. s001-s006)")
    parser.add_argument("--group-file", help="File listing scenarios/groups to run")
    parser.add_argument("--scenario", help="Run single scenario id")
    parser.add_argument(
        "--outdir",
        help="Output base directory (defaults to evaluation/results/experiments)"
    )
    parser.add_argument(
        "--methods",
        help="Comma-separated prompt methods to compare (default: all)",
        default="cot,few_shot"
    )
    args = parser.parse_args()
    
    # Setup output directory
    if args.outdir:
        base_outdir = Path(args.outdir)
    else:
        experiments_base = rc.PROJECT_ROOT / "evaluation" / "results" / "experiments"
        ts = rc._dt.utcnow().strftime("%Y%m%d_%H%M%S")
        base_outdir = experiments_base / f"prompt_comparison_{ts}"
    
    base_outdir.mkdir(parents=True, exist_ok=True)
    
    # Get evaluation targets
    targets = rc.get_targets_from_args(args)
    if not targets:
        print("❌ No targets found. Exiting.")
        return 1
    
    # Get methods to compare
    methods_to_run = args.methods.split(',') if args.methods else list(PROMPT_METHODS.keys())
    
    print(f"\n{'='*80}")
    print("PROMPT METHOD COMPARISON")
    print(f"{'='*80}")
    print(f"\nTargets:  {', '.join(targets)}")
    print(f"Methods:  {', '.join([PROMPT_METHODS[m]['name'] for m in methods_to_run])}")
    print(f"Output:   {base_outdir}\n")
    
    # Run evaluation with each prompt method
    all_results = {}
    for method_key in methods_to_run:
        if method_key not in PROMPT_METHODS:
            print(f"⚠️  Unknown method: {method_key}")
            continue
        
        method_config = PROMPT_METHODS[method_key]
        combined_path = run_scenarios_with_method(
            targets,
            method_key,
            method_config,
            base_outdir
        )
        all_results[method_key] = combined_path
    
    # Compare results
    compare_results(all_results, base_outdir)
    
    print(f"\n{'='*80}")
    print("✅ Evaluation completed")
    print(f"{'='*80}\n")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
