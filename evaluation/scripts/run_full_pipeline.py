#!/usr/bin/env python3
"""Orchestrate end-to-end: run prompt-method comparison, generate per-method metrics,
aggregate them, and write an Excel summary.

Usage examples:
    python3 run_full_pipeline.py --range s001-s005
    python3 run_full_pipeline.py --range s001-s005 --base outputs/method_comparison/myrun
"""
import argparse
import subprocess
import sys
from pathlib import Path
import time

from evaluation.utils.runner_utils import run, find_latest_dir


def main():
    p = argparse.ArgumentParser()
    # Mirror run_prompt_method_comparison.py arguments so callers can use same flags
    p.add_argument("--scenario", "-s", help="Single scenario id")
    p.add_argument("--scenarios", help="Comma-separated list of scenarios")
    p.add_argument("--range", help="Range like s001-s005")
    p.add_argument("--group-file", help="YAML file listing scenarios")
    p.add_argument("--base", help="Base outputs dir for method comparison (optional)")
    args = p.parse_args()

    root = Path.cwd()
    tools_dir = root / "tools"
    if args.base:
        # use provided base (will be used by aggregator and Excel writer)
        base_candidate = Path(args.base)
    else:
        base_candidate = root / "outputs" / "method_comparison"

    # 1) Run prompt-method comparison runner
    cmd = [sys.executable, "run_prompt_method_comparison.py"]
    # forward recognized args so the runner sees the same selection semantics
    if args.scenario:
        cmd += ["--scenario", args.scenario]
    if args.scenarios:
        cmd += ["--scenarios", args.scenarios]
    if args.range:
        cmd += ["--range", args.range]
    if args.group_file:
        cmd += ["--group-file", args.group_file]

    run(cmd, cwd=str(root))

    # 2) Find latest outputs/method_comparison/<ts>/ folder
    base_dir = find_latest_dir(root / "outputs" / "method_comparison")
    print(f"Detected method-comparison run dir: {base_dir}")

    # 3) For each method folder, run generate_metrics_from_combined.py
    for method_dir in sorted([p for p in base_dir.iterdir() if p.is_dir()]):
        combined = None
        for f in method_dir.glob("combined_results*.csv"):
            combined = f
            break
        if combined is None:
            print(f"No combined CSV found for method dir {method_dir}, skipping")
            continue

        outdir = method_dir / "metrics"
        outdir.mkdir(parents=True, exist_ok=True)
           run([sys.executable, str(root / "metrics" / "generation" / "generate_metrics_from_combined.py"),
               "--combined", str(combined), "--outdir", str(outdir)], cwd=str(root))

    # 4) Aggregate per-method metrics into per-metric CSVs + legacy comparison CSV
        run([sys.executable, str(root / "analysis" / "aggregate_method_metrics.py"),
            "--base", str(base_dir)], cwd=str(root))

    # 5) Create Excel summary
        run([sys.executable, str(root / "metrics" / "legacy" / "metrics_to_excel.py"),
            "--base", str(base_dir)], cwd=str(root))

    print("Pipeline complete.")
    print(f"Outputs written under: {base_dir}")
    print(f"- per-method metrics: {base_dir}/<method>/metrics/"
          f"\n- aggregated metrics folder: {base_dir}/metrics/"
          f"\n- Excel summary: {base_dir}/metrics_summary.xlsx")


if __name__ == "__main__":
    main()
