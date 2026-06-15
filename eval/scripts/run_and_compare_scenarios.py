#!/usr/bin/env python3
"""Run scenarios and compare predictions against gold labels.

Example:
  python run_and_compare_scenarios.py --scenarios s061 s062 s063 s064 s065
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import io
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.cila.agent.orchestration.pipeline import CILAPipeline
from src.cila.utils.io.yaml_loader import load_yaml_file


def scenario_dir(project_root: Path, scenario_id: str) -> Path:
    return project_root / "evaluation" / "evaluation_scenarios" / "auto_scenarios_sets" / scenario_id


def run_one(pipeline: CILAPipeline, project_root: Path, scenario_id: str, verbose: bool) -> dict[str, int | str]:
    d = scenario_dir(project_root, scenario_id)
    if not d.exists():
        raise FileNotFoundError(f"Scenario not found: {d}")

    sc = load_yaml_file(d / "scenario.yaml")
    ur = load_yaml_file(d / "user_request.yaml")
    env = load_yaml_file(d / "env.yaml")
    states = load_yaml_file(d / "states.yaml")
    devices = load_yaml_file(d / "devices.yaml")

    cmd = (ur.get("UserCommands") or [""])[0]

    if verbose:
        out = pipeline.execute(
            user_command=cmd,
            env={"devices": devices, "state": env, "constraints": {}, "user_preferences": {}},
            states=states,
            scenario_dir=str(d),
        )
    else:
        # Suppress verbose pipeline logs during batch runs.
        with contextlib.redirect_stdout(io.StringIO()):
            out = pipeline.execute(
                user_command=cmd,
                env={"devices": devices, "state": env, "constraints": {}, "user_preferences": {}},
                states=states,
                scenario_dir=str(d),
            )

    cr = out.constraint_report or {}
    hard = cr.get("hard_report", {})
    soft = cr.get("soft_report", {})
    cons = cr.get("consistency_report", {})

    pred_hard = 0 if hard.get("is_feasible", True) else 1
    pred_soft = 0 if soft.get("is_satisfied", True) else 1
    severity = str(cons.get("severity_level", "none")).lower()
    inconsistencies = cons.get("inconsistencies") or []
    pred_cons = 0 if (severity == "none" and len(inconsistencies) == 0) else 1

    ce = sc.get("ConstraintEvaluation", {})
    gold_hard = 1 if ce.get("HardViolation", False) else 0
    gold_soft = 1 if ce.get("SoftViolation", False) else 0
    gold_cons = 1 if ce.get("ConsistencyViolation", False) else 0

    decision = ((cr.get("decision") or {}).get("decision")) or ("REJECT" if out.rejected else "ACCEPT")

    return {
        "scenario": scenario_id,
        "gold_hard": gold_hard,
        "gold_soft": gold_soft,
        "gold_cons": gold_cons,
        "pred_hard": pred_hard,
        "pred_soft": pred_soft,
        "pred_cons": pred_cons,
        "decision": decision,
        "hard_fp": int(pred_hard == 1 and gold_hard == 0),
        "hard_fn": int(pred_hard == 0 and gold_hard == 1),
        "soft_fp": int(pred_soft == 1 and gold_soft == 0),
        "soft_fn": int(pred_soft == 0 and gold_soft == 1),
        "cons_fp": int(pred_cons == 1 and gold_cons == 0),
        "cons_fn": int(pred_cons == 0 and gold_cons == 1),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run scenarios and export gold-vs-pred comparison")
    parser.add_argument(
        "--scenarios",
        nargs="+",
        required=True,
        help="Scenario IDs, e.g. s061 s062 s063",
    )
    parser.add_argument(
        "--output",
        default="../error_analysis/pilot_run_comparison.csv",
        help="Output CSV path relative to eval/scripts",
    )
    parser.add_argument("--verbose", action="store_true", help="Show pipeline logs")
    args = parser.parse_args()

    pipeline = CILAPipeline()
    rows = [run_one(pipeline, PROJECT_ROOT, sid.lower(), args.verbose) for sid in args.scenarios]

    output_path = (Path(__file__).resolve().parent / args.output).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "scenario",
        "gold_hard",
        "gold_soft",
        "gold_cons",
        "pred_hard",
        "pred_soft",
        "pred_cons",
        "decision",
        "hard_fp",
        "hard_fn",
        "soft_fp",
        "soft_fn",
        "cons_fp",
        "cons_fn",
    ]
    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote: {output_path}")
    for r in rows:
        print(
            f"{r['scenario']}: H {r['pred_hard']}/{r['gold_hard']} | "
            f"S {r['pred_soft']}/{r['gold_soft']} | C {r['pred_cons']}/{r['gold_cons']} | "
            f"decision={r['decision']}"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
