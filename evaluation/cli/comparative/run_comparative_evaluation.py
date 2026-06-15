#!/usr/bin/env python3
"""
Comparative evaluation across multiple prompt methods.

Runs specified scenarios with different prompt implementations and
computes necessity metrics for each method. Results are organized
by date and method for easy comparison.

Usage:
  python3 run_comparative_evaluation.py --range s001-s006
  python3 run_comparative_evaluation.py --range s001-s006 --methods cot,few_shot
"""

import argparse
import sys
from pathlib import Path
from datetime import datetime
import csv

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from evaluation.core import runner_core as rc
from evaluation.cli.adjustment_resolution.generate_evaluation_file import (
    generate_evaluation_file as generate_resolution_eval,
)
from evaluation.cli.adjustment_intent.generate_evaluation_file import (
    generate_evaluation_file as generate_intent_eval,
)


# Available prompt methods
PROMPT_METHODS = {
    "direct": {
        "name": "Direct",
        "flexible": "evaluation.prompts.soft.prompt_direct",
        "conflict": "evaluation.prompts.consistency.prompt_direct",
    },
    "cot": {
        "name": "Chain of Thought (CoT)",
        "flexible": "src.cila.constraints.soft.prompts.prompt_cot",
        "conflict": "src.cila.constraints.consistency.prompts.prompt_cot",
    },
    "sr": {
        "name": "Self-Refinement",
        "flexible": "evaluation.prompts.soft.prompt_sr",
        "conflict": "evaluation.prompts.consistency.prompt_sr",
    },
    "few_shot": {
        "name": "Few-Shot",
        "flexible": "src.cila.constraints.soft.prompts.prompt_fewshot",
        "conflict": "src.cila.constraints.consistency.prompts.prompt_fewshot",
    },
    "cot_sr": {
        "name": "CoT with Self-Refinement",
        "flexible": "src.cila.constraints.soft.prompts.prompt_cot_sr",
        "conflict": "src.cila.constraints.consistency.prompts.prompt_cot_sr",
    },
    "few_cot": {
        "name": "Few-Shot + CoT",
        "flexible": "src.cila.constraints.soft.prompts.prompt_few_cot",
        "conflict": "src.cila.constraints.consistency.prompts.prompt_few_cot",
    },
}


def create_output_structure(base_date_dir):
    """
    Create organized output directory structure with timestamp.
    
    Structure:
    evaluation/
    └── results/
        └── experiments/
            └── 20251208/
                └── 152645_comparative_evaluation/
                    ├── cot/
                    ├── few_shot/
                    ├── comparison_results.csv
                    └── metrics_summary.txt
    """
    # Add timestamp to experiment directory name
    timestamp = datetime.now().strftime("%H%M%S")
    experiment_dir = base_date_dir / f"{timestamp}_comparative_evaluation"
    experiment_dir.mkdir(parents=True, exist_ok=True)
    
    for method_key in PROMPT_METHODS.keys():
        method_dir = experiment_dir / method_key
        method_dir.mkdir(parents=True, exist_ok=True)
    
    return experiment_dir


def run_scenarios_with_method(targets, method_key, method_config, method_outdir):
    """
    Run scenarios with a specific prompt method.
    
    Args:
        targets: List of scenario IDs
        method_key: Key for the method (e.g., "cot", "few_shot")
        method_config: Configuration dict with flexible and conflict prompts
        method_outdir: Output directory for this method
    
    Returns:
        tuple: (combined_path, success_flag)
    """
    method_name = method_config["name"]
    print(f"\n{'='*80}")
    print(f"Running with: {method_name}")
    print(f"{'='*80}")
    
    scenario_count = 0
    error_count = 0
    
    # Run each scenario
    for sid in targets:
        sdir = rc.SCENARIOS_ROOT / sid
        if not sdir.exists():
            print(f"⚠️  Scenario not found: {sdir}")
            error_count += 1
            continue
        
        try:
            print(f"\n[{datetime.now().strftime('%H:%M:%S')}] {sid}...", end=" ", flush=True)
            rc.run_scenario_dir(
                sdir,
                method_outdir,
                prompt_module_flexible=method_config["flexible"],
                prompt_module_conflict=method_config["conflict"],
            )
            print("✓")
            scenario_count += 1
        except Exception as e:
            print(f"✗ {e}")
            error_count += 1
    
    print(f"\n  Completed: {scenario_count}/{len(targets)}")
    if error_count > 0:
        print(f"  Errors: {error_count}")
    
    # Generate combined results
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Generating combined results...", end=" ", flush=True)
    combined_path = method_outdir / f"combined_results_{rc._dt.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
    try:
        rc.write_combined_results(targets, combined_path, method_outdir)
        if combined_path.exists():
            print("✓")
        else:
            print("✗ (file not created)")
            return None, False
    except Exception as e:
        print(f"✗ {e}")
        return None, False
    
    # Generate metrics
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Computing metrics...", end=" ", flush=True)
    try:
        from evaluation.metrics.generation import generate_all_metrics
        generate_all_metrics(combined_path, method_outdir)
        print("✓")
    except Exception as e:
        print(f"⚠️  Metrics generation: {e}")
        return combined_path, True  # Return combined path even if metrics fail

    # Generate adjustment resolution evaluation template for manual review
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Preparing adjustment evaluation file...", end=" ", flush=True)
    try:
        generate_resolution_eval(run_dir=str(method_outdir))
        print("✓")
    except Exception as e:
        print(f"⚠️  Adjustment (resolution) evaluation file: {e}")

    # Generate intent preservation evaluation template for manual review
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Preparing intent preservation evaluation file...", end=" ", flush=True)
    try:
        generate_intent_eval(run_dir=str(method_outdir))
        print("✓")
    except Exception as e:
        print(f"⚠️  Adjustment (intent_preservation) evaluation file: {e}")
    
    return combined_path, True


def extract_metrics(metrics_path):
    """
    Extract metrics from CSV file.
    
    Args:
        metrics_path: Path to metrics CSV (e.g., hard.csv, soft.csv, cons.csv)
    
    Returns:
        dict: Metrics with keys like 'TP', 'FP', 'FN', 'TN', 'Precision', 'Recall', 'F1'
    """
    if not metrics_path.exists():
        return {}
    
    metrics = {}
    try:
        with open(metrics_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                # The CSV has headers like: hard_tp, hard_fp, hard_fn, hard_tn, hard_precision, hard_recall, hard_f1
                # We need to extract the metric part (e.g., "TP" from "hard_tp")
                for key, value in row.items():
                    # Extract metric name from key (e.g., "hard_tp" -> "TP")
                    parts = key.split('_')
                    if len(parts) >= 2:
                        metric_name = parts[-1].upper()
                        # Special handling for metric names
                        if metric_name in ['PRECISION', 'RECALL']:
                            metric_name = metric_name.capitalize()
                        elif metric_name == 'TP':
                            metric_name = 'TP'
                        elif metric_name == 'FP':
                            metric_name = 'FP'
                        elif metric_name == 'FN':
                            metric_name = 'FN'
                        elif metric_name == 'TN':
                            metric_name = 'TN'
                        elif metric_name == 'F1':
                            metric_name = 'F1'
                        
                        try:
                            metrics[metric_name] = float(value)
                        except (ValueError, TypeError):
                            metrics[metric_name] = value
    except Exception as e:
        print(f"Error reading {metrics_path}: {e}")
    
    return metrics


def compare_methods(experiment_dir, targets):
    """
    Compare results across all prompt methods.
    
    Args:
        experiment_dir: Base experiment directory
        targets: List of scenario IDs
    
    Returns:
        dict: Comparison results
    """
    print(f"\n{'='*80}")
    print("COMPARISON SUMMARY")
    print(f"{'='*80}\n")
    
    comparison = {}
    
    # Extract metrics for each method
    for method_key, method_config in PROMPT_METHODS.items():
        method_dir = experiment_dir / method_key
        detection_dir = method_dir / "detection"
        accuracy_dir = method_dir / "constraint_accuracy"
        
        if not detection_dir.exists():
            print(f"⚠️  No metrics found for {method_config['name']}")
            continue
        
        method_name = method_config["name"]
        comparison[method_key] = {
            "name": method_name,
            "hard": extract_metrics(detection_dir / "hard.csv"),
            "soft": extract_metrics(detection_dir / "soft.csv"),
            "cons": extract_metrics(detection_dir / "cons.csv"),
            "accuracy": extract_metrics(accuracy_dir / "constraint_accuracy.csv") if accuracy_dir.exists() else {},
        }
    
    # Display comparison
    if not comparison:
        print("No metrics available for comparison")
        return comparison
    
    constraint_types = ["hard", "soft", "cons", "accuracy"]
    metrics_order = ["TP", "FP", "FN", "TN", "Precision", "Recall", "F1"]
    
    for constraint_type in constraint_types:
        print(f"\n{'─'*80}")
        if constraint_type == "accuracy":
            print(f"Constraint Judgment ACCURACY (All 3 constraints correct)")
        else:
            print(f"{constraint_type.upper()} Constraint Detection")
        print(f"{'─'*80}")
        
        # Header
        print(f"{'Metric':<15}", end="")
        for method_key in comparison.keys():
            method_name = comparison[method_key]["name"]
            print(f"{method_name:>25}", end="")
        print()
        print("─" * 80)
        
        # Rows
        for metric in metrics_order:
            print(f"{metric:<15}", end="")
            for method_key in comparison.keys():
                value = comparison[method_key][constraint_type].get(metric, "N/A")
                if isinstance(value, float):
                    print(f"{value:>25.4f}", end="")
                else:
                    print(f"{str(value):>25}", end="")
            print()
    
    return comparison


def save_comparison_results(experiment_dir, comparison):
    """
    Save comparison results to CSV files.
    
    Args:
        experiment_dir: Base experiment directory
        comparison: Comparison results dict
    """
    constraint_types = ["hard", "soft", "cons", "accuracy"]
    metrics_order = ["TP", "FP", "FN", "TN", "Precision", "Recall", "F1"]
    
    for constraint_type in constraint_types:
        csv_path = experiment_dir / f"comparison_{constraint_type}.csv"
        
        with open(csv_path, 'w', encoding='utf-8', newline='') as f:
            fieldnames = ["metric"] + list(comparison.keys())
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            for metric in metrics_order:
                row = {"metric": metric}
                for method_key in comparison.keys():
                    value = comparison[method_key][constraint_type].get(metric, "N/A")
                    row[method_key] = value
                writer.writerow(row)
        
        print(f"✓ Saved: {csv_path}")


def save_summary(experiment_dir, targets, comparison):
    """
    Save summary of evaluation to text file.
    
    Args:
        experiment_dir: Base experiment directory
        targets: List of scenario IDs
        comparison: Comparison results dict
    """
    summary_path = experiment_dir / "evaluation_summary.txt"
    
    with open(summary_path, 'w', encoding='utf-8') as f:
        f.write("="*80 + "\n")
        f.write("COMPARATIVE EVALUATION SUMMARY\n")
        f.write("="*80 + "\n\n")
        
        f.write(f"Evaluation Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Scenarios: {', '.join(targets)}\n")
        f.write(f"Methods: {', '.join([comparison[k]['name'] for k in comparison.keys()])}\n\n")
        
        f.write("="*80 + "\n")
        f.write("RESULTS\n")
        f.write("="*80 + "\n\n")
        
        constraint_types = ["hard", "soft", "cons", "accuracy"]
        metrics_order = ["Precision", "Recall", "F1"]
        
        for constraint_type in constraint_types:
            f.write(f"\n{constraint_type.upper()} Constraint Detection:\n")
            if constraint_type == "accuracy":
                f.write("(All 3 constraints correct)\n")
            f.write("-"*80 + "\n")
            
            for metric in metrics_order:
                f.write(f"  {metric}:\n")
                for method_key in comparison.keys():
                    value = comparison[method_key][constraint_type].get(metric, "N/A")
                    method_name = comparison[method_key]["name"]
                    if isinstance(value, float):
                        f.write(f"    {method_name}: {value:.4f}\n")
                    else:
                        f.write(f"    {method_name}: {value}\n")
    
    print(f"✓ Saved: {summary_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Run comparative evaluation across prompt methods"
    )
    parser.add_argument("--scenarios", help="Comma-separated scenario ids")
    parser.add_argument("--range", help="Range of scenario ids (e.g. s001-s006)")
    parser.add_argument("--group-file", help="File listing scenarios/groups")
    parser.add_argument("--scenario", help="Single scenario id")
    parser.add_argument(
        "--methods",
        help="Comma-separated methods to compare (default: all)",
        default=",".join(PROMPT_METHODS.keys())
    )
    args = parser.parse_args()
    
    # Get evaluation targets
    targets = rc.get_targets_from_args(args)
    if not targets:
        print("❌ No targets found. Exiting.")
        return 1
    
    # Setup output directory structure
    today = datetime.now().strftime("%Y%m%d")
    base_date_dir = rc.PROJECT_ROOT / "evaluation" / "results" / "experiments" / today
    base_date_dir.mkdir(parents=True, exist_ok=True)
    
    experiment_dir = create_output_structure(base_date_dir)
    
    # Get methods to compare
    methods_to_run = [m.strip() for m in args.methods.split(',') if m.strip()]
    
    print(f"\n{'='*80}")
    print("COMPARATIVE EVALUATION")
    print(f"{'='*80}")
    print(f"\nDate:      {today}")
    print(f"Scenarios: {', '.join(targets)}")
    print(f"Methods:   {', '.join([PROMPT_METHODS[m]['name'] for m in methods_to_run if m in PROMPT_METHODS])}")
    print(f"Output:    {experiment_dir}\n")
    
    # Run evaluation with each prompt method
    all_results = {}
    for method_key in methods_to_run:
        if method_key not in PROMPT_METHODS:
            print(f"⚠️  Unknown method: {method_key}")
            continue
        
        method_config = PROMPT_METHODS[method_key]
        method_outdir = experiment_dir / method_key
        
        combined_path, success = run_scenarios_with_method(
            targets,
            method_key,
            method_config,
            method_outdir
        )
        all_results[method_key] = (combined_path, success)
    
    # Compare results
    comparison = compare_methods(experiment_dir, targets)
    
    # Save comparison results
    if comparison:
        print(f"\n{'='*80}")
        print("Saving Results")
        print(f"{'='*80}\n")
        save_comparison_results(experiment_dir, comparison)
        save_summary(experiment_dir, targets, comparison)
    
    print(f"\n{'='*80}")
    print("✅ Evaluation Completed")
    print(f"{'='*80}")
    print(f"\nResults saved to: {experiment_dir}")
    print(f"Comparison files:")
    print(f"  - comparison_hard.csv")
    print(f"  - comparison_soft.csv")
    print(f"  - comparison_cons.csv")
    print(f"  - comparison_accuracy.csv")
    print(f"  - evaluation_summary.txt\n")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
