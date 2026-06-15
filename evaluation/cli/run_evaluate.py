#!/usr/bin/env python3
"""
Canonical evaluation runner:

- Runs specified scenario(s)
- Writes per-scenario results (via existing `runner_core.run_scenario_dir`)
- Combines latest per-scenario results into a single combined CSV
- Invokes metrics generator to produce metrics output (CSV)

This script is the recommended, canonical way to run experiments end-to-end
when the goal is to obtain evaluation metrics. See `evaluation/README.md`
for examples.
"""
import subprocess
import sys
import argparse
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from evaluation.core import runner_core as rc


def main():
    p = argparse.ArgumentParser(description="Run scenarios and produce evaluation metrics (canonical flow)")
    p.add_argument("--scenarios", help="Comma-separated scenario ids (e.g. s001,s002)")
    p.add_argument("--range", help="Range of scenario ids (e.g. s001-s005)")
    p.add_argument("--group-file", help="File listing scenarios/groups to run")
    p.add_argument("--scenario", help="Run single scenario id")
    p.add_argument("--outdir", help="Output base directory (defaults to evaluation/results/runs)")
    p.add_argument("--no-metrics", action="store_true", help="Do not invoke metrics generator after run")
    args = p.parse_args()

    # If user provided explicit outdir use it; otherwise create a timestamped run folder
    if args.outdir:
        out_base = Path(args.outdir)
    else:
        runs_base = rc.PROJECT_ROOT / "evaluation" / "results" / "runs"
        ts = rc._dt.utcnow().strftime("%Y%m%d_%H%M%S")
        out_base = runs_base / ts
    out_base.mkdir(parents=True, exist_ok=True)
    targets = rc.get_targets_from_args(args)
    if not targets:
        print("No targets found. Exiting.")
        return 1

    # run each scenario
    for sid in targets:
        sdir = rc.SCENARIOS_ROOT / sid
        if not sdir.exists():
            print(f"Warning: scenario dir not found: {sdir} (skipping)")
            continue
        rc.run_scenario_dir(sdir, out_base)

    # write combined CSV inside the run folder
    combined_path = out_base / f"combined_results_{rc._dt.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
    rc.write_combined_results(targets, combined_path, out_base)
    print(f"Wrote combined results: {combined_path}")

    # invoke metrics generator logic in-process to avoid subprocess import path issues
    if not args.no_metrics:
        try:
            from evaluation.metrics.generation import generate_all_metrics

            generate_all_metrics(combined_path, out_base)

            det_dir = out_base / "detection"
            acc_dir = out_base / "constraint_accuracy"

            print(f"Wrote detection metrics to: {det_dir}")
            print(f"Wrote constraint accuracy metrics to: {acc_dir}")
        except Exception as e:
            print("In-process metrics generation failed:", e)
            return 1

    # update `evaluation/results/runs/latest` symlink to point at this run for easy access
    try:
        latest_link = rc.PROJECT_ROOT / "evaluation" / "results" / "runs" / "latest"
        # remove existing link/file if present
        if latest_link.exists() or latest_link.is_symlink():
            try:
                latest_link.unlink()
            except Exception:
                pass
        latest_link.symlink_to(out_base)
        print(f"Updated latest link: {latest_link} -> {out_base}")
    except Exception as e:
        print("Warning: failed to update latest symlink:", e)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
