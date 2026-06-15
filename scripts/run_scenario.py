#!/usr/bin/env python3
"""Single scenario runner for CILA pipeline.

Usage:
  python scripts/run_scenario.py --scenario s032
  python scripts/run_scenario.py --scenario s003 --expect reject
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.cila.agent.orchestration.pipeline import CILAPipeline
from src.cila.utils.io.yaml_loader import load_yaml_file


def run_scenario(scenario_id: str, expected: str | None) -> int:
    scenario_dir = PROJECT_ROOT / "evaluation" / "evaluation_scenarios" / "auto_scenarios_sets" / scenario_id

    if not scenario_dir.exists():
        print(f"Scenario not found: {scenario_dir}")
        return 2

    scenario_yaml = load_yaml_file(scenario_dir / "scenario.yaml")
    user_request = load_yaml_file(scenario_dir / "user_request.yaml")
    env_yaml = load_yaml_file(scenario_dir / "env.yaml")
    states_yaml = load_yaml_file(scenario_dir / "states.yaml")
    devices_yaml = load_yaml_file(scenario_dir / "devices.yaml")

    user_commands = user_request.get("UserCommands", [])
    if not user_commands:
        print("No user command found in user_request.yaml")
        return 2

    user_command = user_commands[0]
    env_context = {
        "devices": devices_yaml,
        "state": env_yaml,
        "constraints": {},
        "user_preferences": {},
    }

    print("=" * 80)
    print(f"Scenario: {scenario_id} | {scenario_yaml.get('Name', 'N/A')}")
    print(f"Command : {user_command}")
    print("=" * 80)

    pipeline = CILAPipeline()
    result = pipeline.execute(
        user_command=user_command,
        env=env_context,
        states=states_yaml,
        scenario_dir=str(scenario_dir),
    )

    constraint_report = result.constraint_report or {}
    hard_report = constraint_report.get("hard_report", {})
    soft_report = constraint_report.get("soft_report", {})
    decision = (constraint_report.get("decision") or {}).get("decision", "N/A")

    print("\n[Summary]")
    print(f"success : {result.success}")
    print(f"rejected: {result.rejected}")
    print(f"decision: {decision}")
    print(f"hard    : {'OK' if hard_report.get('is_feasible') else 'VIOLATED'}")
    print(f"soft    : {'OK' if soft_report.get('is_satisfied') else 'VIOLATED'}")
    if soft_report.get("violations"):
        v = soft_report["violations"][0]
        print(f"soft[0] : {v.get('rule_id', 'unknown')} - {v.get('description', '')}")
    if result.rationale:
        print(f"rationale: {result.rationale}")

    if expected is None:
        return 0

    if expected == "reject" and result.rejected:
        print("\nExpectation check: PASS (rejected)")
        return 0
    if expected == "accept" and not result.rejected:
        print("\nExpectation check: PASS (accepted)")
        return 0

    print("\nExpectation check: FAIL")
    return 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a single scenario through CILA pipeline")
    parser.add_argument("--scenario", "-s", required=True, help="Scenario id, e.g. s032")
    parser.add_argument(
        "--expect",
        choices=["accept", "reject"],
        default=None,
        help="Optional expected final status",
    )
    args = parser.parse_args()

    return run_scenario(args.scenario.lower(), args.expect)


if __name__ == "__main__":
    raise SystemExit(main())
