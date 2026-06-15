#!/usr/bin/env python3
"""
Aggregate per-method metrics produced under `outputs_method_comparison/<ts>/` into
a single comparison CSV.

Usage:
  python3 aggregate_method_metrics.py --base outputs_method_comparison/20251201_191849

If `--base` is omitted, the script will pick the most-recent directory under
`outputs_method_comparison/`.
"""

import csv
import argparse
from pathlib import Path
import argparse

from evaluation.analysis.aggregation.aggregator_methods import find_latest_base, run_aggregate


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", help="Base outputs/method_comparison/<ts> directory (optional)")
    args = parser.parse_args()

    root = Path("outputs") / "method_comparison"
    if args.base:
        base = Path(args.base)
    else:
        base = find_latest_base(root)

    if not base or not base.exists():
        print("No method-comparison base directory found under outputs/method_comparison/")
        return 1

    metrics_root, out_path = run_aggregate(base)
    print(f"Wrote per-metric CSVs under: {metrics_root}")
    print(f"Also wrote legacy comparison CSV: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
