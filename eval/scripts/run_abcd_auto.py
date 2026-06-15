#!/usr/bin/env python3
"""Convenience wrapper to run A/B/C/D comparative evaluation with optional LLM judge.

This script wraps `run_abcd_comparative.py` and exposes common flags:
- variants (A B C D or subset)
- scenarios / range / all-auto
- enable/disable LLM judge and pass judge_config

Example:
  python run_abcd_auto.py --all-auto --variants A B C D --with-llm-judge
  python run_abcd_auto.py --range s001-s010 --variants A B --with-llm-judge --llm-judge-max-cases 10
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
RUN_SCRIPT = SCRIPT_DIR / "run_abcd_comparative.py"


def build_cmd(args: argparse.Namespace) -> list[str]:
    cmd = [sys.executable, str(RUN_SCRIPT)]

    if args.scenarios:
        cmd.extend(["--scenarios", *args.scenarios])
    elif args.range:
        cmd.extend(["--range", args.range])
    elif args.all_auto:
        cmd.append("--all-auto")

    if args.variants:
        cmd.extend(["--variants", *args.variants])

    if args.output_dir:
        cmd.extend(["--output-dir", args.output_dir])

    if args.no_live_progress:
        cmd.append("--no-live-progress")

    if args.progress_style:
        cmd.extend(["--progress-style", args.progress_style])

    if args.no_scoreboard:
        cmd.append("--no-scoreboard")

    if args.visualize:
        cmd.append("--visualize")

    if args.with_llm_judge:
        # pass through llm judge options
        if args.llm_judge_task:
            cmd.extend(["--llm-judge-task", args.llm_judge_task])
        if args.llm_judge_config:
            cmd.extend(["--llm-judge-config", args.llm_judge_config])
        if args.llm_judge_max_cases is not None:
            cmd.extend(["--llm-judge-max-cases", str(args.llm_judge_max_cases)])
        if args.llm_judge_dry_run:
            cmd.append("--llm-judge-dry-run")
    else:
        cmd.append("--no-llm-judge")

    return cmd


def main() -> int:
    p = argparse.ArgumentParser(description="Run A/B/C/D comparative evaluation with optional LLM judge")
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--scenarios", nargs="+", help="Scenario IDs to run (e.g., s061 s062)")
    group.add_argument("--range", help="Range like s001-s010")
    group.add_argument("--all-auto", action="store_true", help="Run all auto scenarios")

    p.add_argument("--variants", nargs="+", default=["A", "B", "C", "D"], help="Variants to run")
    p.add_argument("--output-dir", default="../logs/comparative", help="Output dir relative to eval/scripts")
    p.add_argument("--no-live-progress", action="store_true")
    p.add_argument("--progress-style", choices=["spinner", "dots", "minimal"], default="spinner")
    p.add_argument("--no-scoreboard", action="store_true")
    p.add_argument("--visualize", action="store_true")

    p.add_argument("--with-llm-judge", action="store_true", help="Run LLM judge automatically after runs")
    # Default to only running adjustment request review (do not run all LLM tasks by default)
    p.add_argument("--llm-judge-task", default="adjustment_request_review")
    p.add_argument("--llm-judge-config", default=str(Path(__file__).resolve().parents[1] / "llm_judge" / "judge_config.yaml"))
    p.add_argument("--llm-judge-max-cases", type=int, default=None)
    p.add_argument("--llm-judge-dry-run", action="store_true")

    args = p.parse_args()

    if not RUN_SCRIPT.exists():
        print(f"Runner script not found: {RUN_SCRIPT}")
        return 1

    cmd = build_cmd(args)
    print("Running command:", " ".join(cmd))

    env = os.environ.copy()
    try:
        subprocess.run(cmd, check=True, cwd=str(SCRIPT_DIR), env=env)
    except subprocess.CalledProcessError as e:
        print(f"Command failed with exit code {e.returncode}")
        return e.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
