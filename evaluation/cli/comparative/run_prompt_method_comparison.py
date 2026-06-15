#!/usr/bin/env python3
"""
Run the same scenarios with multiple prompt-description methods and store outputs
separately so results can be compared.

Thin wrapper that delegates to `evaluation.core.runner_core`.
"""
import sys
from pathlib import Path
import argparse
from datetime import datetime as _dt

# Ensure project root is on sys.path so `from src...` imports work when
# running this script from a subdirectory inside `evaluation/`.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from evaluation.core import runner_core as rc
from src.cila.config.constants import PROMPT_FLEX, PROMPT_CON

METHOD_KEYS = ["FEW", "COT", "FEWCOT", "COTSR"]
METHOD_NAMES = {
    "FEW": "fewshot",
    "COT": "cot",
    "FEWCOT": "fewshot_cot",
    "COTSR": "cot_self_refine",
}


SCENARIOS_ROOT = PROJECT_ROOT / "evaluation" / "evaluation_scenarios" / "auto_scenarios_sets"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", "-s", help="Single scenario id")
    parser.add_argument("--scenarios", help="Comma-separated list of scenarios")
    parser.add_argument("--range", help="Range like s001-s005")
    parser.add_argument("--group-file", help="YAML file listing scenarios")
    args = parser.parse_args()

    try:
        targets = rc.get_targets_from_args(args, SCENARIOS_ROOT)
    except Exception as e:
        print(f"Invalid target specification: {e}")
        return 1
    if not targets:
        print("No targets found.")
        return 1

    ts = _dt.utcnow().strftime("%Y%m%d_%H%M%S")
    base = PROJECT_ROOT / "evaluation" / "outputs" / "method_comparison" / ts
    base.mkdir(parents=True, exist_ok=True)

    # Execute methods in the required order
    for key in METHOD_KEYS:
        name = METHOD_NAMES.get(key, key)
        print(f"\n=== Running method {key} ({name}) ===")
        method_dir = base / name
        method_dir.mkdir(parents=True, exist_ok=True)

        # prompt modules for flexible and consistency detection
        prompt_flex = PROMPT_FLEX.get(key)
        prompt_con = PROMPT_CON.get(key)

        for sid in targets:
            sdir = SCENARIOS_ROOT / sid
            if not sdir.exists():
                sdir = sdir.with_name(sid.upper())
            if not sdir.exists():
                print(f"Scenario not found, skipping: {sid}")
                continue
            # run the scenario with the selected prompt modules; write into method_dir
            rc.run_scenario_dir(sdir, method_dir, prompt_module_flexible=prompt_flex, prompt_module_conflict=prompt_con)

        # after running all targets for this method, write combined CSV
        rng = f"{targets[0]}-{targets[-1]}" if len(targets) > 1 else targets[0]
        combined_path = method_dir / f"combined_results_{rng}.csv"
        rc.write_combined_results(targets, combined_path, method_dir)
        print(f"Wrote combined CSV for method {key}: {combined_path}")

    print(f"\nAll methods completed. Results under: {base}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
