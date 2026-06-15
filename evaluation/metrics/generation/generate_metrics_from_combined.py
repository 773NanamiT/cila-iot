#!/usr/bin/env python3
"""
Generate detection and constraint accuracy evaluation metrics from a combined CSV.

Produces the following folder structure under the provided output base
(`--outdir` or default `evaluation/outputs/metrics/<ts>/`):

- detection/
  - hard.csv  (fields: hard_tp,hard_fp,hard_fn,hard_tn,hard_precision,hard_recall,hard_f1)
  - soft.csv  (soft_tp,...)
  - cons.csv  (cons_tp,...)

- constraint_accuracy/
  - constraint_accuracy.csv (accuracy_tp,accuracy_fn,accuracy)
  - by_violation_type/
    - Hard.csv (accuracy_tp,accuracy_fn,accuracy,count)
    - Soft.csv (accuracy_tp,accuracy_fn,accuracy,count)
    - Consistency.csv (accuracy_tp,accuracy_fn,accuracy,count)
    - None.csv (accuracy_tp,accuracy_fn,accuracy,count)
    - All.csv (accuracy_tp,accuracy_fn,accuracy,count)

Usage:
  python3 generate_metrics_from_combined.py --combined PATH/TO/combined.csv

If `--combined` is omitted, the script will try to find the most-recent
`combined_results_*.csv` under `../outputs/*/` relative to the script.
"""

import argparse
from datetime import datetime
from pathlib import Path

from evaluation.metrics.generation.metrics_factory import generate_all_metrics


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--combined", help="Path to combined CSV (overrides auto-discovery)")
    parser.add_argument("--outdir", help="Base output directory for metrics (optional)")
    args = parser.parse_args()

    eval_dir = Path(__file__).resolve().parents[2]

    combined_path = None
    if args.combined:
        combined_path = Path(args.combined)
    else:
        # auto-discover: evaluation/outputs/*/combined_results_*.csv
        from evaluation.metrics.core import find_latest_combined
        combined_path = find_latest_combined(eval_dir)

    if not combined_path or not combined_path.exists():
        print("No combined CSV found. Provide --combined PATH to a combined_results CSV.")
        return 1

    # default outdir -> use evaluation/outputs/runs/<ts>/
    if args.outdir:
        out_base = Path(args.outdir)
    else:
        ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        out_base = eval_dir / "outputs" / "metrics" / ts

    try:
        generate_all_metrics(combined_path, out_base)
        det_dir = out_base / "detection"
        acc_dir = out_base / "constraint_accuracy"
        category_dir = acc_dir / "by_violation_type"
        print(f"Wrote detection metrics to: {det_dir}")
        print(f"Wrote constraint accuracy metrics to: {acc_dir}")
        print(f"Wrote constraint accuracy by ViolationType to: {category_dir}")
        return 0
    except Exception as e:
        print(f"Error generating metrics: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
