#!/usr/bin/env python3
"""Run eval detailed logging for A/B/C/D backends and compare the results.

This wrapper reuses run_eval_with_detailed_logs.py for each backend profile,
so the resulting logs, CSVs, scoreboards, and optional judge outputs stay
identical to the normal eval workflow.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any


SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parents[1]
RUNNER_SCRIPT = SCRIPT_DIR / "run_eval_with_detailed_logs.py"
SCENARIO_ROOT = PROJECT_ROOT / "evaluation" / "evaluation_scenarios" / "auto_scenarios_sets"

VARIANT_PROFILES: dict[str, dict[str, str]] = {
    # A: hard/soft = LLM zero-shot direct, consistency = LLM direct
    "A": {
        "hard": "LLM",
        "soft": "LLM",
        "cons": "LLM",
        "hard_agent_mode": "zero_shot",
        "soft_agent_mode": "zero_shot",
        "cons_prompt_module": "evaluation.prompts.consistency.prompt_direct",
    },
    # B: hard/soft = LLM zero-shot direct, consistency = LLM CoT
    "B": {
        "hard": "LLM",
        "soft": "LLM",
        "cons": "LLM",
        "hard_agent_mode": "zero_shot",
        "soft_agent_mode": "zero_shot",
        "cons_prompt_module": "evaluation.prompts.consistency.prompt_cot",
    },
    # C: hard/soft = LLM tool-calling, consistency = LLM direct
    "C": {
        "hard": "SRC",
        "soft": "SRC",
        "cons": "LLM",
        "hard_agent_mode": "tool",
        "soft_agent_mode": "tool",
        "cons_prompt_module": "evaluation.prompts.consistency.prompt_direct",
    },
    # D: hard/soft = LLM tool-calling, consistency = LLM CoT
    "D": {
        "hard": "SRC",
        "soft": "SRC",
        "cons": "LLM",
        "hard_agent_mode": "tool",
        "soft_agent_mode": "tool",
        "cons_prompt_module": "evaluation.prompts.consistency.prompt_cot",
    },
}

BACKEND_ENV_KEYS = (
    "CILA_USE_EVALUATION_PROMPTS",
    "CILA_HARD_BACKEND",
    "CILA_SOFT_BACKEND",
    "CILA_CONS_BACKEND",
    "CILA_HARD_AGENT_MODE",
    "CILA_SOFT_AGENT_MODE",
    "CILA_CONS_PROMPT_MODULE",
)


def list_auto_scenarios() -> list[str]:
    scenario_ids: list[str] = []
    if not SCENARIO_ROOT.exists():
        return scenario_ids
    for child in SCENARIO_ROOT.iterdir():
        if child.is_dir() and re.fullmatch(r"s\d{3}", child.name.lower()):
            scenario_ids.append(child.name.lower())
    scenario_ids.sort()
    return scenario_ids


def parse_range(range_expr: str) -> list[str]:
    match = re.fullmatch(r"(s\d{3})-(s\d{3})", range_expr.lower())
    if not match:
        raise ValueError("Range must be like s001-s010")

    start = int(match.group(1)[1:])
    end = int(match.group(2)[1:])
    if end < start:
        raise ValueError("Range end must be >= start")

    return [f"s{i:03d}" for i in range(start, end + 1)]


def scenario_selection_args(args: argparse.Namespace) -> list[str]:
    if args.scenarios:
        return ["--scenarios", *[sid.lower() for sid in args.scenarios]]
    if args.scenario_range:
        return ["--range", args.scenario_range]
    return ["--all-auto"]


def normalize_variants(raw_variants: list[str] | None) -> list[str]:
    variants = [variant.upper() for variant in (raw_variants or ["A", "B", "C", "D"])]
    unknown = [variant for variant in variants if variant not in VARIANT_PROFILES]
    if unknown:
        raise ValueError(f"Unknown variants: {unknown}. Available: {sorted(VARIANT_PROFILES)}")
    return variants


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    if not path.exists() or path.stat().st_size == 0:
        return []
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def to_float(value: Any) -> float:
    try:
        return float(value)
    except Exception:
        return 0.0


def to_int(value: Any) -> int:
    try:
        return int(float(value))
    except Exception:
        return 0


def apply_variant_env(env: dict[str, str], variant_key: str) -> None:
    for key in BACKEND_ENV_KEYS:
        env.pop(key, None)

    profile = VARIANT_PROFILES[variant_key]
    env["CILA_USE_EVALUATION_PROMPTS"] = "1"
    env["CILA_HARD_BACKEND"] = profile["hard"]
    env["CILA_SOFT_BACKEND"] = profile["soft"]
    env["CILA_CONS_BACKEND"] = profile["cons"]
    env["CILA_HARD_AGENT_MODE"] = profile["hard_agent_mode"]
    env["CILA_SOFT_AGENT_MODE"] = profile["soft_agent_mode"]
    env["CILA_CONS_PROMPT_MODULE"] = profile["cons_prompt_module"]


def build_runner_command(base_args: list[str], output_dir: Path, run_name: str, args: argparse.Namespace) -> list[str]:
    cmd = [
        sys.executable,
        str(RUNNER_SCRIPT),
        *base_args,
        "--output-dir",
        str(output_dir),
        "--run-name",
        run_name,
    ]

    if args.verbose:
        cmd.append("--verbose")
    if args.no_live_progress:
        cmd.append("--no-live-progress")
    if args.progress_style:
        cmd.extend(["--progress-style", args.progress_style])
    if args.no_llm_judge:
        cmd.append("--no-llm-judge")
    if args.llm_judge_task:
        cmd.extend(["--llm-judge-task", args.llm_judge_task])
    if args.llm_judge_config:
        cmd.extend(["--llm-judge-config", args.llm_judge_config])
    if args.llm_judge_max_cases is not None:
        cmd.extend(["--llm-judge-max-cases", str(args.llm_judge_max_cases)])
    if args.llm_judge_dry_run:
        cmd.append("--llm-judge-dry-run")
    if args.no_scoreboard:
        cmd.append("--no-scoreboard")
    if args.visualize:
        cmd.append("--visualize")

    return cmd


def run_variant(
    variant_key: str,
    base_args: list[str],
    output_dir: Path,
    args: argparse.Namespace,
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    run_name = variant_key

    cmd = build_runner_command(base_args, output_dir, run_name, args)
    env = os.environ.copy()
    apply_variant_env(env, variant_key)

    print("\n" + "=" * 80)
    print(f"Running variant {variant_key}")
    print("Command:", " ".join(cmd))
    print("=" * 80)
    subprocess.run(cmd, check=True, cwd=str(SCRIPT_DIR), env=env)

    return output_dir / run_name


def build_comparison_files(
    comparison_root: Path,
    variant_run_dirs: dict[str, Path],
    variants: list[str],
) -> None:
    per_variant_rows: dict[str, list[dict[str, str]]] = {}
    per_variant_by_scenario: dict[str, dict[str, dict[str, str]]] = {}

    for variant_key in variants:
        run_dir = variant_run_dirs[variant_key]
        summary_csv = run_dir / "run_summary.csv"
        rows = read_csv_rows(summary_csv)
        if not rows:
            raise SystemExit(f"run_summary.csv not found or empty: {summary_csv}")
        per_variant_rows[variant_key] = rows
        per_variant_by_scenario[variant_key] = {
            row.get("scenario", ""): row for row in rows if row.get("scenario")
        }

    long_rows: list[dict[str, Any]] = []
    matrix_rows: list[dict[str, Any]] = []
    metrics: dict[str, Any] = {
        "generated_at": datetime.now().isoformat(),
        "variants": variants,
        "variant_runs": {variant: str(variant_run_dirs[variant]) for variant in variants},
        "by_variant": {},
    }

    scenario_order = [row["scenario"] for row in per_variant_rows[variants[0]] if row.get("scenario")]

    for variant_key in variants:
        rows = per_variant_rows[variant_key]
        total = len(rows)
        metrics["by_variant"][variant_key] = {
            "scenario_count": total,
            "accepted_count": sum(1 for row in rows if not to_int(row.get("rejected", 0))),
            "rejected_count": sum(1 for row in rows if to_int(row.get("rejected", 0))),
            "perfect_match_count": sum(
                1 for row in rows
                if to_int(row.get("hard_match", 0)) and to_int(row.get("soft_match", 0)) and to_int(row.get("cons_match", 0))
            ),
            "base_score_3_mean": (
                sum(to_int(row.get("hard_match", 0)) + to_int(row.get("soft_match", 0)) + to_int(row.get("cons_match", 0)) for row in rows) / total
                if total else 0.0
            ),
            "hard_match_rate": (sum(to_int(row.get("hard_match", 0)) for row in rows) / total if total else 0.0),
            "soft_match_rate": (sum(to_int(row.get("soft_match", 0)) for row in rows) / total if total else 0.0),
            "cons_match_rate": (sum(to_int(row.get("cons_match", 0)) for row in rows) / total if total else 0.0),
            "avg_execution_time_ms": (
                sum(to_float(row.get("execution_time_ms", 0.0)) for row in rows) / total if total else 0.0
            ),
            "avg_llm_total_tokens": (
                sum(to_float(row.get("llm_total_tokens", 0.0)) for row in rows) / total if total else 0.0
            ),
            "avg_llm_call_count": (
                sum(to_float(row.get("llm_call_count", 0.0)) for row in rows) / total if total else 0.0
            ),
        }

        for row in rows:
            base_score_3 = to_int(row.get("hard_match", 0)) + to_int(row.get("soft_match", 0)) + to_int(row.get("cons_match", 0))
            long_rows.append(
                {
                    "variant": variant_key,
                    "scenario": row.get("scenario", ""),
                    "scenario_name": row.get("scenario_name", ""),
                    "scenario_type": row.get("scenario_type", ""),
                    "decision": row.get("decision", ""),
                    "hard_match": to_int(row.get("hard_match", 0)),
                    "soft_match": to_int(row.get("soft_match", 0)),
                    "cons_match": to_int(row.get("cons_match", 0)),
                    "base_score_3": base_score_3,
                    "execution_time_ms": to_float(row.get("execution_time_ms", 0.0)),
                    "llm_total_tokens": to_int(row.get("llm_total_tokens", 0)),
                    "llm_call_count": to_int(row.get("llm_call_count", 0)),
                    "rejected": to_int(row.get("rejected", 0)),
                    "success": to_int(row.get("success", 0)),
                }
            )

    for scenario_id in scenario_order:
        matrix_row: dict[str, Any] = {"scenario": scenario_id}
        for variant_key in variants:
            row = per_variant_by_scenario[variant_key].get(scenario_id, {})
            base_score_3 = to_int(row.get("hard_match", 0)) + to_int(row.get("soft_match", 0)) + to_int(row.get("cons_match", 0))
            matrix_row[f"{variant_key}_decision"] = row.get("decision", "")
            matrix_row[f"{variant_key}_hard_match"] = to_int(row.get("hard_match", 0))
            matrix_row[f"{variant_key}_soft_match"] = to_int(row.get("soft_match", 0))
            matrix_row[f"{variant_key}_cons_match"] = to_int(row.get("cons_match", 0))
            matrix_row[f"{variant_key}_base_score_3"] = base_score_3
            matrix_row[f"{variant_key}_execution_time_ms"] = to_float(row.get("execution_time_ms", 0.0))
            matrix_row[f"{variant_key}_llm_total_tokens"] = to_int(row.get("llm_total_tokens", 0))
            matrix_row[f"{variant_key}_llm_call_count"] = to_int(row.get("llm_call_count", 0))
        matrix_rows.append(matrix_row)

    long_csv = comparison_root / "comparison_summary.csv"
    matrix_csv = comparison_root / "comparison_matrix.csv"
    metrics_json = comparison_root / "comparison_metrics.json"
    manifest_json = comparison_root / "comparison_manifest.json"

    comparison_root.mkdir(parents=True, exist_ok=True)

    long_fields = [
        "variant",
        "scenario",
        "scenario_name",
        "scenario_type",
        "decision",
        "hard_match",
        "soft_match",
        "cons_match",
        "base_score_3",
        "execution_time_ms",
        "llm_total_tokens",
        "llm_call_count",
        "rejected",
        "success",
    ]
    with long_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=long_fields)
        writer.writeheader()
        writer.writerows(long_rows)

    matrix_fields = ["scenario"]
    for variant_key in variants:
        matrix_fields.extend(
            [
                f"{variant_key}_decision",
                f"{variant_key}_hard_match",
                f"{variant_key}_soft_match",
                f"{variant_key}_cons_match",
                f"{variant_key}_base_score_3",
                f"{variant_key}_execution_time_ms",
                f"{variant_key}_llm_total_tokens",
                f"{variant_key}_llm_call_count",
            ]
        )
    with matrix_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=matrix_fields)
        writer.writeheader()
        writer.writerows(matrix_rows)

    metrics_json.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    manifest_json.write_text(
        json.dumps(
            {
                "generated_at": datetime.now().isoformat(),
                "variants": variants,
                "variant_runs": {variant: str(variant_run_dirs[variant]) for variant in variants},
                "runner": str(RUNNER_SCRIPT),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print("\n" + "=" * 80)
    print("Comparison outputs written")
    print(f"  {long_csv}")
    print(f"  {matrix_csv}")
    print(f"  {metrics_json}")
    print(f"  {manifest_json}")
    print("=" * 80)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run eval detailed logs for A/B/C/D and compare them")
    parser.add_argument(
        "--scenarios",
        nargs="+",
        help="Specific scenario IDs to run (e.g., s001 s002). If omitted, run all.",
    )
    parser.add_argument(
        "--range",
        dest="scenario_range",
        help="Scenario range (e.g., s001-s030). Ignored when --scenarios is set.",
    )
    parser.add_argument(
        "--all-auto",
        action="store_true",
        help="Run all auto scenarios (default when no scenario selector is provided)",
    )
    parser.add_argument(
        "--variants",
        nargs="+",
        default=None,
        help="Variant keys to run (default: A B C D)",
    )
    parser.add_argument(
        "--output-dir",
        default="../logs/comparative",
        help="Output directory relative to eval/scripts (default: ../logs/comparative)",
    )
    parser.add_argument("--verbose", action="store_true", help="Print pipeline logs during execution")
    parser.add_argument(
        "--no-live-progress",
        action="store_true",
        help="Disable live progress indicator while each scenario is running",
    )
    parser.add_argument(
        "--progress-style",
        choices=["spinner", "dots", "minimal"],
        default="spinner",
        help="Live progress rendering style",
    )
    parser.add_argument(
        "--no-llm-judge",
        action="store_true",
        help="Skip automatic LLM judging after run output is generated",
    )
    # Default to only running the adjustment request review LLM task
    parser.add_argument(
        "--llm-judge-task",
        default="adjustment_request_review",
        help="Task for LLM judge (default: adjustment_request_review)",
    )
    parser.add_argument(
        "--llm-judge-config",
        default=None,
        help="Path to LLM judge config yaml",
    )
    parser.add_argument(
        "--llm-judge-max-cases",
        type=int,
        default=None,
        help="Optional max cases for LLM judge",
    )
    parser.add_argument(
        "--llm-judge-dry-run",
        action="store_true",
        help="Run LLM judge in dry-run mode",
    )
    parser.add_argument(
        "--no-scoreboard",
        action="store_true",
        help="Skip automatic scenario scoreboard generation after run",
    )
    parser.add_argument(
        "--visualize",
        action="store_true",
        help="Generate visualization charts and HTML report after scoreboard generation",
    )
    args = parser.parse_args()

    scenario_args = scenario_selection_args(args)
    if args.scenarios:
        scenario_ids = [sid.lower() for sid in args.scenarios]
    elif args.scenario_range:
        scenario_ids = parse_range(args.scenario_range)
    else:
        scenario_ids = list_auto_scenarios()

    if not scenario_ids:
        raise SystemExit("No scenarios to run")

    variants = normalize_variants(args.variants)
    output_base = (SCRIPT_DIR / args.output_dir).resolve()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    if len(variants) == 1:
        variant_key = variants[0]
        output_base.mkdir(parents=True, exist_ok=True)
        cmd = build_runner_command(scenario_args, output_base, variant_key, args)
        env = os.environ.copy()
        apply_variant_env(env, variant_key)
        print("\n" + "=" * 80)
        print(f"Running eval for variant {variant_key}")
        print("Command:", " ".join(cmd))
        print("=" * 80)
        subprocess.run(cmd, check=True, cwd=str(SCRIPT_DIR), env=env)
        return 0

    comparison_root = output_base / f"comparison_{timestamp}"
    comparison_root.mkdir(parents=True, exist_ok=True)

    variant_run_dirs: dict[str, Path] = {}
    for variant_key in variants:
        variant_run_dirs[variant_key] = run_variant(variant_key, scenario_args, comparison_root, args)

    build_comparison_files(comparison_root, variant_run_dirs, variants)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
