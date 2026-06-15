#!/usr/bin/env python3
"""Combine per-metric CSVs into a single Excel workbook with separate sheets.

Usage: python3 metrics_to_excel.py --base <base_dir>

This script prefers `pandas`. If pandas is not installed it prints an
installation hint and exits with non-zero status.
"""
import argparse
import sys

from pathlib import Path
from evaluation.metrics.excel_utils import find_metric_files


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--base", required=True, help="Base outputs directory for method comparison")
    p.add_argument("--out", help="Output Excel path (optional)")
    args = p.parse_args()

    base = Path(args.base)
    metrics_root = base / "metrics"
    if not metrics_root.exists():
        print(f"Metrics folder not found: {metrics_root}")
        sys.exit(2)

    files = find_metric_files(metrics_root)

    try:
        import pandas as pd
    except Exception:
        print("pandas is required to run this script. Install with: pip install pandas openpyxl")
        sys.exit(3)

    dfs = {}
    for name, fp in files.items():
        if not fp:
            print(f"Warning: missing file for sheet '{name}': {metrics_root} (skipping)")
            continue
        try:
            dfs[name] = pd.read_csv(fp)
        except Exception as e:
            print(f"Failed to read {fp}: {e}")
            sys.exit(4)

    out_path = Path(args.out) if args.out else base / "metrics_summary.xlsx"
    try:
        with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
            for sheet, df in dfs.items():
                df.to_excel(writer, sheet_name=sheet, index=False)
    except Exception as e:
        print(f"Failed to write Excel file: {e}")
        sys.exit(5)

    print(f"Wrote Excel workbook: {out_path}")


if __name__ == "__main__":
    main()
