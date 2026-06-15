#!/usr/bin/env python3
"""Run evaluation scenarios and write detailed logs under eval/logs.

This runner is designed to keep evaluation workflows self-contained in eval/.
It stores:
- per-scenario structured JSON
- per-scenario raw pipeline stdout log
- run summary CSV
- aggregate metrics JSON
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import io
import json
import re
import os
import subprocess
import threading
import time
from datetime import datetime
from pathlib import Path
import sys
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.cila.agent.orchestration.pipeline import CILAPipeline
from src.cila.utils.io.yaml_loader import load_yaml_file
from src.cila.utils.llm_usage_tracker import reset_usage_tracker, snapshot_usage_tracker

SCENARIO_ROOT = PROJECT_ROOT / "evaluation" / "evaluation_scenarios" / "auto_scenarios_sets"
LLM_JUDGE_SCRIPT = PROJECT_ROOT / "eval" / "llm_judge" / "run_llm_judge.py"
LLM_JUDGE_DEFAULT_CONFIG = PROJECT_ROOT / "eval" / "llm_judge" / "judge_config.yaml"
SCOREBOARD_SCRIPT = PROJECT_ROOT / "eval" / "scripts" / "build_scenario_scoreboard.py"
VISUALIZATION_SCRIPT = PROJECT_ROOT / "eval" / "scripts" / "build_visualizations.py"
REPORT_SCRIPT = PROJECT_ROOT / "eval" / "scripts" / "build_run_report.py"


def resolve_report_output_dir(run_dir: Path) -> Path:
        """Resolve report output root from run directory structure.

        Normal run:
            eval/logs/run_YYYYMMDD_HHMMSS -> eval/reports/run_YYYYMMDD_HHMMSS

        Comparative run:
            eval/logs/comparative/comparison_YYYYMMDD_HHMMSS/A ->
            eval/reports/comparison_YYYYMMDD_HHMMSS/A
        """
        default_root = PROJECT_ROOT / "eval" / "reports"

        parts = list(run_dir.parts)
        if "comparative" in parts:
                parent = run_dir.parent
                if parent.name.startswith("comparison_"):
                        return default_root / parent.name

        return default_root


def _supports_ansi() -> bool:
    return bool(sys.__stdout__.isatty() and os.getenv("TERM") not in (None, "", "dumb"))


def _c(text: str, color: str) -> str:
    if not _supports_ansi():
        return text
    colors = {
        "green": "\033[32m",
        "red": "\033[31m",
        "yellow": "\033[33m",
        "cyan": "\033[36m",
        "reset": "\033[0m",
    }
    return f"{colors.get(color, '')}{text}{colors['reset']}"


def _console_print(msg: str, end: str = "\n") -> None:
    sys.__stdout__.write(msg + end)
    sys.__stdout__.flush()


class LiveProgress:
    def __init__(self, enabled: bool, style: str = "spinner"):
        self.enabled = enabled and sys.__stdout__.isatty()
        self.style = style
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._start_ts = 0.0
        self._label = ""

    def start(self, label: str) -> None:
        if not self.enabled:
            return
        self._label = label
        self._start_ts = time.time()
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self) -> None:
        spinner = ["|", "/", "-", "\\"]
        dots = [".", "..", "...", "...."]
        i = 0
        while not self._stop.is_set():
            elapsed = time.time() - self._start_ts
            if self.style == "dots":
                marker = dots[i % len(dots)]
                line = f"\r{_c('[RUNNING]', 'yellow')} {self._label} {marker} {elapsed:5.1f}s"
            elif self.style == "minimal":
                line = f"\r{_c('[RUNNING]', 'yellow')} {self._label} {elapsed:5.1f}s"
            else:
                marker = spinner[i % len(spinner)]
                line = f"\r{_c('[RUNNING]', 'yellow')} {self._label} {marker} {elapsed:5.1f}s"
            _console_print(line, end="")
            i += 1
            time.sleep(0.2)

    def stop(self, ok: bool, summary: str) -> None:
        if not self.enabled:
            return
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=1.0)
        elapsed = time.time() - self._start_ts
        status = _c("[DONE]", "green") if ok else _c("[FAIL]", "red")
        _console_print(f"\r{status} {self._label} {summary} ({elapsed:5.1f}s)")


def list_auto_scenarios() -> list[str]:
    ids: list[str] = []
    if not SCENARIO_ROOT.exists():
        return ids
    for child in SCENARIO_ROOT.iterdir():
        if child.is_dir() and re.fullmatch(r"s\d{3}", child.name.lower()):
            ids.append(child.name.lower())
    ids.sort()
    return ids


def parse_range(range_expr: str) -> list[str]:
    m = re.fullmatch(r"(s\d{3})-(s\d{3})", range_expr.lower())
    if not m:
        raise ValueError("Range must be like s001-s010")

    start = int(m.group(1)[1:])
    end = int(m.group(2)[1:])
    if end < start:
        raise ValueError("Range end must be >= start")

    return [f"s{i:03d}" for i in range(start, end + 1)]


def scenario_dir(scenario_id: str) -> Path:
    return SCENARIO_ROOT / scenario_id


def extract_rule_ids_from_text(text: str) -> list[str]:
    if not text:
        return []
    ids = re.findall(r"\b([HSC]\d+)\b", text.upper())
    return sorted(set(ids))


def extract_rule_ids_from_items(items: list[Any]) -> list[str]:
    found: set[str] = set()
    for item in items:
        if isinstance(item, dict):
            for key in ("rule_id", "rule", "constraint_id", "id", "type"):
                val = item.get(key)
                if isinstance(val, str):
                    for rid in extract_rule_ids_from_text(val):
                        found.add(rid)
            dumped = json.dumps(item, ensure_ascii=False)
            for rid in extract_rule_ids_from_text(dumped):
                found.add(rid)
        elif isinstance(item, str):
            for rid in extract_rule_ids_from_text(item):
                found.add(rid)
    return sorted(found)


def extract_pred_rule_ids(constraint_report: dict[str, Any]) -> dict[str, list[str]]:
    hard = constraint_report.get("hard_report", {})
    soft = constraint_report.get("soft_report", {})
    cons = constraint_report.get("consistency_report", {})
    if not cons:
        cons = constraint_report.get("cons_report", {})

    hard_ids = extract_rule_ids_from_items(hard.get("violations") or [])
    soft_ids = extract_rule_ids_from_items(soft.get("violations") or [])
    cons_ids = extract_rule_ids_from_items(cons.get("inconsistencies") or [])
    return {
        "pred_hard_rule_ids": hard_ids,
        "pred_soft_rule_ids": soft_ids,
        "pred_cons_rule_ids": cons_ids,
    }


def extract_gold_rule_ids(scenario_yaml: dict[str, Any]) -> dict[str, list[str]]:
    violated = (scenario_yaml.get("GoldLabels") or {}).get("ViolatedConstraints", {})
    hard_ids = [str(x).upper() for x in (violated.get("Hard") or [])]
    soft_ids = [str(x).upper() for x in (violated.get("Soft") or [])]
    cons_ids = [str(x).upper() for x in (violated.get("Consistency") or [])]
    return {
        "gold_hard_rule_ids": sorted(set(hard_ids)),
        "gold_soft_rule_ids": sorted(set(soft_ids)),
        "gold_cons_rule_ids": sorted(set(cons_ids)),
    }


def infer_scenario_type(gold_hard: int, gold_soft: int, gold_cons: int) -> str:
    total = gold_hard + gold_soft + gold_cons
    if total == 0:
        return "none"
    if total == 1:
        return "single"
    return "multi"


def extract_consistency_reason(raw_stdout: str, constraint_report: dict[str, Any]) -> dict[str, str]:
    cons = constraint_report.get("consistency_report", {})
    if not cons:
        cons = constraint_report.get("cons_report", {})
    diagnostics = cons.get("diagnostics") or {}

    if diagnostics:
        parsed_summary = diagnostics.get("parsed_summary") or {}
        parsed_full = diagnostics.get("parsed_full") or {}
        raw_reply = diagnostics.get("raw_reply") or ""

        summary = parsed_summary.get("step5_synthesis") or parsed_full.get("reasoning") or raw_reply
        summary = re.sub(r"\s+", " ", str(summary)).strip()

        return {
            "consistency_reason_summary": summary,
            "consistency_conflict_type": str(parsed_summary.get("type") or parsed_full.get("type") or ""),
            "consistency_conflict_flag": str(parsed_summary.get("conflict") if parsed_summary.get("conflict") is not None else "").lower(),
            "consistency_classifier_payload": json.dumps(diagnostics, ensure_ascii=False),
        }

    # Pick the latest classifier result line so we can compare case-by-case rationale quality.
    matches = re.findall(r"\[ConsConstraintAgent\] Result #\d+:\s*(.+)", raw_stdout)
    payload = matches[-1] if matches else ""

    reason = ""
    m_step = re.search(r"step5_synthesis['\"]?\s*:\s*['\"](.+?)['\"]\s*}\s*$", payload)
    if m_step:
        reason = m_step.group(1)
    else:
        m_step2 = re.search(r"step5_synthesis['\"]?\s*:\s*['\"](.+?)['\"]", payload)
        if m_step2:
            reason = m_step2.group(1)

    m_type = re.search(r"['\"]type['\"]\s*:\s*['\"]([^'\"]+)['\"]", payload)
    conflict_type = m_type.group(1) if m_type else ""

    m_conf = re.search(r"['\"]conflict['\"]\s*:\s*(True|False|true|false)", payload)
    conflict_flag = (m_conf.group(1).lower() if m_conf else "")

    summary = reason or payload
    summary = re.sub(r"\s+", " ", summary).strip()

    return {
        "consistency_reason_summary": summary,
        "consistency_conflict_type": conflict_type,
        "consistency_conflict_flag": conflict_flag,
        "consistency_classifier_payload": payload,
    }


def join_ids(ids: list[str]) -> str:
    return "|".join(ids)


def safe_json(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {str(k): safe_json(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [safe_json(v) for v in obj]
    if isinstance(obj, tuple):
        return [safe_json(v) for v in obj]
    if isinstance(obj, datetime):
        return obj.isoformat()
    return obj


def extract_pred(constraint_report: dict[str, Any]) -> dict[str, int | str | int]:
    hard = constraint_report.get("hard_report", {})
    soft = constraint_report.get("soft_report", {})
    cons = constraint_report.get("consistency_report", {})
    if not cons:
        # Compatibility with older key name seen in display code.
        cons = constraint_report.get("cons_report", {})

    hard_violations = hard.get("violations") or []
    soft_violations = soft.get("violations") or []
    inconsistencies = cons.get("inconsistencies") or []
    severity = str(cons.get("severity_level", "none")).lower()

    pred_hard = 0 if hard.get("is_feasible", True) else 1
    pred_soft = 0 if soft.get("is_satisfied", True) else 1
    pred_cons = 0 if (severity == "none" and len(inconsistencies) == 0) else 1

    decision = ((constraint_report.get("decision") or {}).get("decision")) or "UNKNOWN"

    return {
        "pred_hard": pred_hard,
        "pred_soft": pred_soft,
        "pred_cons": pred_cons,
        "decision": decision,
        "hard_violations_count": len(hard_violations),
        "soft_violations_count": len(soft_violations),
        "cons_inconsistencies_count": len(inconsistencies),
    }


def extract_gold(scenario_yaml: dict[str, Any]) -> dict[str, int]:
    ce = scenario_yaml.get("ConstraintEvaluation", {})
    return {
        "gold_hard": 1 if ce.get("HardViolation", False) else 0,
        "gold_soft": 1 if ce.get("SoftViolation", False) else 0,
        "gold_cons": 1 if ce.get("ConsistencyViolation", False) else 0,
    }


def confusion(pred: int, gold: int) -> dict[str, int]:
    return {
        "tp": int(pred == 1 and gold == 1),
        "fp": int(pred == 1 and gold == 0),
        "fn": int(pred == 0 and gold == 1),
        "tn": int(pred == 0 and gold == 0),
    }


def prf_from_counts(tp: int, fp: int, fn: int) -> dict[str, float | None]:
    precision = (tp / (tp + fp)) if (tp + fp) > 0 else None
    recall = (tp / (tp + fn)) if (tp + fn) > 0 else None
    f1 = None
    if precision is not None and recall is not None and (precision + recall) > 0:
        f1 = 2 * precision * recall / (precision + recall)
    return {
        "precision": precision,
        "recall": recall,
        "f1": f1,
    }


def build_run_dirs(output_base: Path, run_name: str | None) -> dict[str, Path]:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir_name = run_name or f"run_{ts}"
    run_dir = output_base / run_dir_name
    scenario_json_dir = run_dir / "scenarios"
    stdout_dir = run_dir / "stdout"
    stderr_dir = run_dir / "stderr"
    manual_dir = run_dir / "manual_labeling"

    scenario_json_dir.mkdir(parents=True, exist_ok=True)
    stdout_dir.mkdir(parents=True, exist_ok=True)
    stderr_dir.mkdir(parents=True, exist_ok=True)
    manual_dir.mkdir(parents=True, exist_ok=True)

    return {
        "run_dir": run_dir,
        "scenario_json_dir": scenario_json_dir,
        "stdout_dir": stdout_dir,
        "stderr_dir": stderr_dir,
        "manual_dir": manual_dir,
    }


def write_prefill_label_sheets(rows: list[dict[str, Any]], manual_dir: Path) -> dict[str, Path]:
    consistency_rows: list[dict[str, Any]] = []
    hard_soft_rows: list[dict[str, Any]] = []
    multi_rows: list[dict[str, Any]] = []
    adjustment_rows: list[dict[str, Any]] = []

    for r in rows:
        case_id = r["scenario"]
        user_command = r.get("user_command", "")

        if int(r.get("cons_fp", 0)) == 1 or int(r.get("cons_fn", 0)) == 1:
            error_kind = "fp" if int(r.get("cons_fp", 0)) == 1 else "fn"
            auto_fp_type = ""
            if error_kind == "fp":
                if int(r.get("pred_hard", 0)) == 1:
                    auto_fp_type = "hard_overlap"
                else:
                    auto_fp_type = "ambiguity_overreach"

            consistency_rows.append(
                {
                    "case_id": case_id,
                    "user_command": user_command,
                    "error_kind": error_kind,
                    "fp_type": auto_fp_type if error_kind == "fp" else "",
                    "cr1": "",
                    "cr2": "",
                    "cr3": "",
                    "cr4": "",
                    "primary_cause": "",
                    "fix_hint": "",
                    "auto_error_bucket": "C",
                    "auto_sub_error_hint": "manual_required",
                    "consistency_reason_summary": r.get("consistency_reason_summary", ""),
                    "consistency_conflict_type": r.get("consistency_conflict_type", ""),
                    "consistency_conflict_flag": r.get("consistency_conflict_flag", ""),
                    "error_bucket_manual": "",
                    "sub_error_manual": "",
                    "review_notes": "",
                }
            )

        for ctype in ("hard", "soft"):
            if int(r.get(f"{ctype}_fn", 0)) == 1 or int(r.get(f"{ctype}_fp", 0)) == 1:
                error_kind = "fn" if int(r.get(f"{ctype}_fn", 0)) == 1 else "fp"
                hard_soft_rows.append(
                    {
                        "case_id": case_id,
                        "constraint_type": ctype,
                        "fn_type": error_kind,
                        "ur1": "",
                        "ur2": "",
                        "ur3": "",
                        "ur4": "",
                        "ur5": "",
                        "rooted_in_understanding": "",
                        "fix_hint": "",
                        "auto_error_bucket": "H" if ctype == "hard" else "S",
                        "auto_sub_error_hint": "manual_required",
                        "user_command": user_command,
                        "gold_rule_ids": r.get(f"gold_{ctype}_rule_ids", ""),
                        "pred_rule_ids": r.get(f"pred_{ctype}_rule_ids", ""),
                        "error_bucket_manual": "",
                        "sub_error_manual": "",
                        "review_notes": "",
                    }
                )

        if str(r.get("scenario_type", "")) == "multi":
            gold_union = set(filter(None, (r.get("gold_hard_rule_ids", "") + "|" + r.get("gold_soft_rule_ids", "") + "|" + r.get("gold_cons_rule_ids", "")).split("|")))
            pred_union = set(filter(None, (r.get("pred_hard_rule_ids", "") + "|" + r.get("pred_soft_rule_ids", "") + "|" + r.get("pred_cons_rule_ids", "")).split("|")))
            missed = sorted(gold_union - pred_union)
            false_pos = sorted(pred_union - gold_union)

            multi_rows.append(
                {
                    "case_id": case_id,
                    "missed_constraints": join_ids(missed),
                    "false_positives": join_ids(false_pos),
                    "mr1": "",
                    "mr2": "",
                    "mr3": "",
                    "mr4": "",
                    "summary": "",
                    "auto_error_bucket": "M",
                    "auto_sub_error_hint": "manual_required",
                    "user_command": user_command,
                    "error_bucket_manual": "",
                    "sub_error_manual": "",
                    "review_notes": "",
                }
            )

        # Adjustment request review is evaluated for all cases.
        # The judge additionally reads rich context from scenarios/<case_id>.json.
        adjustment_rows.append(
            {
                "case_id": case_id,
                "user_command": user_command,
                "decision": r.get("decision", ""),
                "scenario_type": r.get("scenario_type", ""),
                "gold_hard": r.get("gold_hard", ""),
                "gold_soft": r.get("gold_soft", ""),
                "gold_cons": r.get("gold_cons", ""),
                "pred_hard": r.get("pred_hard", ""),
                "pred_soft": r.get("pred_soft", ""),
                "pred_cons": r.get("pred_cons", ""),
                "notes": "",
            }
        )

    consistency_csv = manual_dir / "error_analysis_consistency_review_prefill.csv"
    hard_soft_csv = manual_dir / "error_analysis_hard_soft_review_prefill.csv"
    multi_csv = manual_dir / "multi_constraint_review_prefill.csv"
    adjustment_csv = manual_dir / "adjustment_request_review_prefill.csv"

    consistency_fields = [
        "case_id", "user_command", "error_kind", "fp_type", "cr1", "cr2", "cr3", "cr4",
        "primary_cause", "fix_hint", "auto_error_bucket", "auto_sub_error_hint",
        "consistency_reason_summary", "consistency_conflict_type", "consistency_conflict_flag",
        "error_bucket_manual", "sub_error_manual", "review_notes",
    ]
    hard_soft_fields = [
        "case_id", "constraint_type", "fn_type", "ur1", "ur2", "ur3", "ur4", "ur5",
        "rooted_in_understanding", "fix_hint", "auto_error_bucket", "auto_sub_error_hint",
        "user_command", "gold_rule_ids", "pred_rule_ids", "error_bucket_manual",
        "sub_error_manual", "review_notes",
    ]
    multi_fields = [
        "case_id", "missed_constraints", "false_positives", "mr1", "mr2", "mr3", "mr4",
        "summary", "auto_error_bucket", "auto_sub_error_hint", "user_command",
        "error_bucket_manual", "sub_error_manual", "review_notes",
    ]
    adjustment_fields = [
        "case_id", "user_command", "decision", "scenario_type",
        "gold_hard", "gold_soft", "gold_cons", "pred_hard", "pred_soft", "pred_cons",
        "notes",
    ]

    def write_csv(path: Path, data: list[dict[str, Any]], fieldnames: list[str]) -> None:
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            if data:
                writer.writerows(data)

    write_csv(consistency_csv, consistency_rows, consistency_fields)
    write_csv(hard_soft_csv, hard_soft_rows, hard_soft_fields)
    write_csv(multi_csv, multi_rows, multi_fields)
    write_csv(adjustment_csv, adjustment_rows, adjustment_fields)

    return {
        "consistency_csv": consistency_csv,
        "hard_soft_csv": hard_soft_csv,
        "multi_csv": multi_csv,
        "adjustment_csv": adjustment_csv,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run scenarios and write detailed eval logs")

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--scenarios", nargs="+", help="Scenario IDs, e.g. s061 s062 s063")
    group.add_argument("--range", dest="scenario_range", help="Scenario range, e.g. s061-s065")
    group.add_argument("--all-auto", action="store_true", help="Run all auto scenarios")

    parser.add_argument(
        "--output-dir",
        default="../logs",
        help="Output directory relative to eval/scripts (default: ../logs)",
    )
    parser.add_argument("--run-name", default=None, help="Optional run folder name")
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
        help="Live progress rendering style (default: spinner)",
    )
    parser.add_argument(
        "--no-llm-judge",
        action="store_true",
        help="Skip automatic LLM judging after run output is generated",
    )
    parser.add_argument(
        "--llm-judge-task",
        default="all",
        help="Task for LLM judge (default: all)",
    )
    parser.add_argument(
        "--llm-judge-config",
        default=str(LLM_JUDGE_DEFAULT_CONFIG),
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

    if args.scenarios:
        scenario_ids = [s.lower() for s in args.scenarios]
    elif args.scenario_range:
        scenario_ids = parse_range(args.scenario_range)
    else:
        scenario_ids = list_auto_scenarios()

    if not scenario_ids:
        raise SystemExit("No scenarios to run")

    output_base = (Path(__file__).resolve().parent / args.output_dir).resolve()
    dirs = build_run_dirs(output_base, args.run_name)

    pipeline = CILAPipeline()
    rows: list[dict[str, Any]] = []

    total = len(scenario_ids)
    for idx, sid in enumerate(scenario_ids, 1):
        sdir = scenario_dir(sid)
        if not sdir.exists():
            print(f"[WARN] scenario not found: {sid}")
            continue

        scenario_yaml = load_yaml_file(sdir / "scenario.yaml")
        user_request_yaml = load_yaml_file(sdir / "user_request.yaml")
        env_yaml = load_yaml_file(sdir / "env.yaml")
        states_yaml = load_yaml_file(sdir / "states.yaml")
        devices_yaml = load_yaml_file(sdir / "devices.yaml")

        user_command = (user_request_yaml.get("UserCommands") or [""])[0]
        env_context = {
            "devices": devices_yaml,
            "state": env_yaml,
            "constraints": {},
            "user_preferences": {},
        }

        stdout_buffer = io.StringIO()
        stderr_buffer = io.StringIO()

        progress = LiveProgress(enabled=not args.no_live_progress, style=args.progress_style)
        progress_label = f"[{idx}/{total}] {sid}"
        progress.start(progress_label)
        reset_usage_tracker()

        ok = True
        try:
            with contextlib.redirect_stdout(stdout_buffer), contextlib.redirect_stderr(stderr_buffer):
                result = pipeline.execute(
                    user_command=user_command,
                    env=env_context,
                    states=states_yaml,
                    scenario_dir=str(sdir),
                )
        except Exception:
            ok = False
            progress.stop(False, "pipeline exception")
            raise

        raw_stdout = stdout_buffer.getvalue()
        raw_stderr = stderr_buffer.getvalue()
        if args.verbose:
            print(raw_stdout, end="")
            if raw_stderr:
                print(raw_stderr, end="", file=sys.stderr)

        (dirs["stdout_dir"] / f"{sid}.log").write_text(raw_stdout, encoding="utf-8")
        (dirs["stderr_dir"] / f"{sid}.log").write_text(raw_stderr, encoding="utf-8")

        result_dict = result.to_dict()
        constraint_report = result.constraint_report or {}
        token_usage = snapshot_usage_tracker()
        pred = extract_pred(constraint_report)
        gold = extract_gold(scenario_yaml)
        pred_ids = extract_pred_rule_ids(constraint_report)
        gold_ids = extract_gold_rule_ids(scenario_yaml)
        cons_reason = extract_consistency_reason(raw_stdout, constraint_report)
        scenario_type = infer_scenario_type(gold["gold_hard"], gold["gold_soft"], gold["gold_cons"])

        hard_cf = confusion(pred["pred_hard"], gold["gold_hard"])
        soft_cf = confusion(pred["pred_soft"], gold["gold_soft"])
        cons_cf = confusion(pred["pred_cons"], gold["gold_cons"])

        row = {
            "scenario": sid,
            "scenario_name": scenario_yaml.get("Name", ""),
            "scenario_type": scenario_type,
            "user_command": user_command,
            "trace_id": result.trace_id,
            "request_id": result.request_id,
            "decision": pred["decision"] if pred["decision"] != "UNKNOWN" else ("REJECT" if result.rejected else "ACCEPT"),
            "success": int(bool(result.success)),
            "rejected": int(bool(result.rejected)),
            "gold_hard": gold["gold_hard"],
            "gold_soft": gold["gold_soft"],
            "gold_cons": gold["gold_cons"],
            "pred_hard": pred["pred_hard"],
            "pred_soft": pred["pred_soft"],
            "pred_cons": pred["pred_cons"],
            "gold_hard_rule_ids": join_ids(gold_ids["gold_hard_rule_ids"]),
            "gold_soft_rule_ids": join_ids(gold_ids["gold_soft_rule_ids"]),
            "gold_cons_rule_ids": join_ids(gold_ids["gold_cons_rule_ids"]),
            "pred_hard_rule_ids": join_ids(pred_ids["pred_hard_rule_ids"]),
            "pred_soft_rule_ids": join_ids(pred_ids["pred_soft_rule_ids"]),
            "pred_cons_rule_ids": join_ids(pred_ids["pred_cons_rule_ids"]),
            "consistency_reason_summary": cons_reason["consistency_reason_summary"],
            "consistency_conflict_type": cons_reason["consistency_conflict_type"],
            "consistency_conflict_flag": cons_reason["consistency_conflict_flag"],
            "hard_tp": hard_cf["tp"],
            "hard_fp": hard_cf["fp"],
            "hard_fn": hard_cf["fn"],
            "hard_tn": hard_cf["tn"],
            "soft_tp": soft_cf["tp"],
            "soft_fp": soft_cf["fp"],
            "soft_fn": soft_cf["fn"],
            "soft_tn": soft_cf["tn"],
            "cons_tp": cons_cf["tp"],
            "cons_fp": cons_cf["fp"],
            "cons_fn": cons_cf["fn"],
            "cons_tn": cons_cf["tn"],
            "hard_violations_count": pred["hard_violations_count"],
            "soft_violations_count": pred["soft_violations_count"],
            "cons_inconsistencies_count": pred["cons_inconsistencies_count"],
            "trace_entries_count": len(result.trace_entries or []),
            "proposals_count": len(result.proposals or []),
            "errors_count": len(result.errors or []),
            "stderr_lines_count": len([ln for ln in raw_stderr.splitlines() if ln.strip()]),
            "execution_time_ms": result.execution_time_ms,
            "round1_understanding_sec": (result.layer_timings or {}).get("round1_understanding", 0.0),
            "round2_constraint_sec": (result.layer_timings or {}).get("round2_constraint_reasoning", 0.0),
            # Pipeline stores round3 in keys: round3_optimization / round3_adjust_spec.
            "round3_adjustment_sec": (result.layer_timings or {}).get("round3_optimization", (result.layer_timings or {}).get("round3_adjustment_optimization", 0.0)),
            "round3_adjust_spec_sec": (result.layer_timings or {}).get("round3_adjust_spec", 0.0),
            "llm_prompt_tokens": int(token_usage.get("prompt_tokens", 0)),
            "llm_completion_tokens": int(token_usage.get("completion_tokens", 0)),
            "llm_total_tokens": int(token_usage.get("total_tokens", 0)),
            "llm_call_count": int(token_usage.get("call_count", 0)),
            "llm_usage_by_model_json": json.dumps(token_usage.get("by_model", {}), ensure_ascii=False),
        }
        rows.append(row)

        scenario_payload = {
            "scenario": sid,
            "scenario_name": scenario_yaml.get("Name"),
            "user_command": user_command,
            "gold": gold,
            "gold_rule_ids": gold_ids,
            "prediction": {
                "pred_hard": pred["pred_hard"],
                "pred_soft": pred["pred_soft"],
                "pred_cons": pred["pred_cons"],
                "decision": row["decision"],
                "pred_rule_ids": pred_ids,
            },
            "consistency_classifier": cons_reason,
            "phase_outputs": {
                "round1_understanding": {
                    "normalized_request": result_dict.get("normalized_request"),
                    "parsed_commands": result_dict.get("parsed_commands"),
                    "intent": result_dict.get("intent"),
                },
                "round2_constraint_reasoning": {
                    "constraint_report": constraint_report,
                },
                "round3_adjustment_optimization": {
                    "adjustment_spec": result_dict.get("adjustment_spec"),
                    "proposals": result_dict.get("proposals"),
                    "final_command": result_dict.get("final_command"),
                    "rejection_reason": result_dict.get("rejection_reason"),
                },
            },
            "timings": {
                "layer_timings": result_dict.get("layer_timings"),
                "execution_time_ms": result_dict.get("execution_time_ms"),
                "started_at": result_dict.get("started_at"),
                "completed_at": result_dict.get("completed_at"),
                "token_usage": token_usage,
            },
            "runtime_diagnostics": {
                "stderr": raw_stderr,
            },
            "trace": {
                "trace_log": result_dict.get("trace_log"),
                "trace_entries": result_dict.get("trace_entries"),
            },
            "raw_result": result_dict,
        }

        json_path = dirs["scenario_json_dir"] / f"{sid}.json"
        json_path.write_text(json.dumps(safe_json(scenario_payload), ensure_ascii=False, indent=2), encoding="utf-8")

        print(
            f"{sid}: decision={row['decision']} | "
            f"H {row['pred_hard']}/{row['gold_hard']} "
            f"S {row['pred_soft']}/{row['gold_soft']} "
            f"C {row['pred_cons']}/{row['gold_cons']}"
        )
        progress.stop(ok, f"decision={row['decision']}")

    if not rows:
        raise SystemExit("No scenarios executed")

    summary_csv = dirs["run_dir"] / "run_summary.csv"
    fieldnames = list(rows[0].keys())
    with summary_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    prefill_paths = write_prefill_label_sheets(rows, dirs["manual_dir"])

    metrics: dict[str, Any] = {
        "run_name": dirs["run_dir"].name,
        "scenario_count": len(rows),
        "generated_at": datetime.now().isoformat(),
        "paths": {
            "run_dir": str(dirs["run_dir"]),
            "summary_csv": str(summary_csv),
            "scenario_json_dir": str(dirs["scenario_json_dir"]),
            "stdout_dir": str(dirs["stdout_dir"]),
            "stderr_dir": str(dirs["stderr_dir"]),
            "manual_dir": str(dirs["manual_dir"]),
            "prefill_consistency_csv": str(prefill_paths["consistency_csv"]),
            "prefill_hard_soft_csv": str(prefill_paths["hard_soft_csv"]),
            "prefill_multi_csv": str(prefill_paths["multi_csv"]),
            "prefill_adjustment_csv": str(prefill_paths["adjustment_csv"]),
            "python": sys.version,
            "cwd": os.getcwd(),
        },
    }

    total_prompt_tokens = sum(int(r.get("llm_prompt_tokens", 0)) for r in rows)
    total_completion_tokens = sum(int(r.get("llm_completion_tokens", 0)) for r in rows)
    total_tokens = sum(int(r.get("llm_total_tokens", 0)) for r in rows)
    total_calls = sum(int(r.get("llm_call_count", 0)) for r in rows)
    metrics["token_usage"] = {
        "prompt_tokens": total_prompt_tokens,
        "completion_tokens": total_completion_tokens,
        "total_tokens": total_tokens,
        "llm_call_count": total_calls,
        "avg_total_tokens_per_scenario": (total_tokens / len(rows)) if rows else 0.0,
        "avg_llm_calls_per_scenario": (total_calls / len(rows)) if rows else 0.0,
    }

    for key in ["hard", "soft", "cons"]:
        tp = sum(int(r[f"{key}_tp"]) for r in rows)
        fp = sum(int(r[f"{key}_fp"]) for r in rows)
        fn = sum(int(r[f"{key}_fn"]) for r in rows)
        tn = sum(int(r[f"{key}_tn"]) for r in rows)
        metrics[key] = {
            "confusion": {"tp": tp, "fp": fp, "fn": fn, "tn": tn},
            "scores": prf_from_counts(tp, fp, fn),
        }

    metrics_json = dirs["run_dir"] / "metrics.json"
    metrics_json.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")

    print("-")
    print(f"Wrote run directory: {dirs['run_dir']}")
    print(f"Wrote summary CSV: {summary_csv}")
    print(f"Wrote metrics JSON: {metrics_json}")
    print(f"Wrote prefill consistency sheet: {prefill_paths['consistency_csv']}")
    print(f"Wrote prefill hard/soft sheet: {prefill_paths['hard_soft_csv']}")
    print(f"Wrote prefill multi sheet: {prefill_paths['multi_csv']}")
    print(f"Wrote prefill adjustment sheet: {prefill_paths['adjustment_csv']}")

    # Optional: auto-run configurable LLM judge
    if args.no_llm_judge:
        print("Skipped LLM judge (--no-llm-judge)")
    elif not os.getenv("OPENAI_API_KEY"):
        print("Skipped LLM judge (OPENAI_API_KEY is not set)")
    elif not LLM_JUDGE_SCRIPT.exists():
        print(f"Skipped LLM judge (script not found): {LLM_JUDGE_SCRIPT}")
    else:
        judge_cmd = [
            sys.executable,
            str(LLM_JUDGE_SCRIPT),
            "--run-dir",
            str(dirs["run_dir"]),
            "--task",
            str(args.llm_judge_task),
            "--config",
            str(args.llm_judge_config),
        ]
        if args.llm_judge_max_cases is not None:
            judge_cmd.extend(["--max-cases", str(args.llm_judge_max_cases)])
        if args.llm_judge_dry_run:
            judge_cmd.append("--dry-run")

        print("-")
        print("Running LLM judge automatically...")
        print("Command:", " ".join(judge_cmd))
        try:
            subprocess.run(judge_cmd, check=True)
            print("LLM judge completed.")
        except subprocess.CalledProcessError as e:
            print(f"LLM judge failed with exit code: {e.returncode}")

    # Auto-generate scenario scoreboard for one-command workflow.
    if args.no_scoreboard:
        print("Skipped scoreboard generation (--no-scoreboard)")
    elif not SCOREBOARD_SCRIPT.exists():
        print(f"Skipped scoreboard generation (script not found): {SCOREBOARD_SCRIPT}")
    else:
        scoreboard_cmd = [
            sys.executable,
            str(SCOREBOARD_SCRIPT),
            "--run-dir",
            str(dirs["run_dir"]),
        ]

        print("-")
        print("Generating scenario scoreboards automatically...")
        print("Command:", " ".join(scoreboard_cmd))
        try:
            subprocess.run(scoreboard_cmd, check=True)
            print("Scenario scoreboards generated.")
        except subprocess.CalledProcessError as e:
            print(f"Scoreboard generation failed with exit code: {e.returncode}")

    # Auto-generate visualization charts and report
    if args.visualize:
        if not VISUALIZATION_SCRIPT.exists():
            print(f"Skipped visualization (script not found): {VISUALIZATION_SCRIPT}")
        else:
            viz_cmd = [
                sys.executable,
                str(VISUALIZATION_SCRIPT),
                "--run-dir",
                str(dirs["run_dir"]),
            ]

            print("-")
            print("Generating visualization charts automatically...")
            print("Command:", " ".join(viz_cmd))
            try:
                subprocess.run(viz_cmd, check=True)
                print("Visualizations generated. Open scenario_report.html to view.")
            except subprocess.CalledProcessError as e:
                print(f"Visualization generation failed with exit code: {e.returncode}")

    if not REPORT_SCRIPT.exists():
        print(f"Skipped report generation (script not found): {REPORT_SCRIPT}")
    else:
        report_output_dir = resolve_report_output_dir(dirs["run_dir"])
        report_cmd = [
            sys.executable,
            str(REPORT_SCRIPT),
            "--run-dir",
            str(dirs["run_dir"]),
            "--output-dir",
            str(report_output_dir),
        ]

        print("-")
        print("Generating report bundle automatically...")
        print("Command:", " ".join(report_cmd))
        try:
            subprocess.run(report_cmd, check=True)
            print("Report bundle generated.")
        except subprocess.CalledProcessError as e:
            print(f"Report generation failed with exit code: {e.returncode}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
