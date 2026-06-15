#!/usr/bin/env python3
"""
CLI wrapper to run scenarios using `user_request.yaml` as input.

Thin wrapper that delegates to `evaluation.core.runner_core`.
"""
import sys
import argparse
from datetime import datetime as _dt
from pathlib import Path

# Ensure project root is on sys.path so `from src...` imports work when
# running this script from a subdirectory inside `evaluation/`.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from evaluation.core import runner_core as rc

SCENARIOS_ROOT = PROJECT_ROOT / "evaluation" / "evaluation_scenarios" / "auto_scenarios_sets"

# Default output base: prefer `evaluation/outputs`, fall back to legacy `analysis_outputs`.
OUTPUT_BASE: Path = PROJECT_ROOT / "evaluation" / "outputs"
if not OUTPUT_BASE.exists():
    OUTPUT_BASE = PROJECT_ROOT / "analysis_outputs"


def main():
    parser = argparse.ArgumentParser(description="Run user_request.yaml scenarios")
    parser.add_argument("--scenario", "-s", help="Specific scenario id (e.g. s001) or directory name", default=None)
    parser.add_argument("--scenarios", help="Comma-separated list of scenarios (e.g. s001,s002)", default=None)
    parser.add_argument("--range", help="Range of scenarios (e.g. s001-s005)", default=None)
    parser.add_argument("--group-file", help="YAML file listing scenarios or groups of scenarios", default=None)
    parser.add_argument("--prompt-flex", help="Prompt module for flexible mode", default=None)
    parser.add_argument("--prompt-con", help="Prompt module for conflict mode", default=None)

    args = parser.parse_args()

    # Build target scenario list
    try:
        targets = rc.get_targets_from_args(args, SCENARIOS_ROOT)
    except Exception as e:
        print(f"Invalid target specification: {e}")
        return

    # If user asked for explicit list/range/group, create a timestamped outputs dir
    if args.scenarios or args.range or args.group_file:
        ts = _dt.utcnow().strftime("%Y%m%d_%H%M%S")
        out_dir_ts = PROJECT_ROOT / "evaluation" / "outputs" / ts
        out_dir_ts.mkdir(parents=True, exist_ok=True)
        global OUTPUT_BASE
        OUTPUT_BASE = out_dir_ts

    for candidate in targets:
        sdir = SCENARIOS_ROOT / candidate
        if not sdir.exists():
            sdir = SCENARIOS_ROOT / candidate.upper()
        if not sdir.exists():
            print(f"指定されたシナリオが見つかりません: {candidate}")
            continue
        rc.run_scenario_dir(sdir, OUTPUT_BASE, prompt_module_flexible=args.prompt_flex, prompt_module_conflict=args.prompt_con)

    # After running selected scenarios, produce combined CSV if this was an explicit run
    if args.scenarios or args.range or args.group_file:
        rng = args.range if args.range else (args.scenarios.replace(',', '_') if args.scenarios else "custom")
        combined_path = OUTPUT_BASE / f"combined_results_{rng}.csv"
        rc.write_combined_results(targets, combined_path, OUTPUT_BASE)

    # Aggregate metrics and attempt Excel export from the OUTPUT_BASE
    rc.aggregate_and_export(OUTPUT_BASE)


if __name__ == "__main__":
    main()
