#!/usr/bin/env python3
"""Deterministic (program) re-evaluation for adjustment_request_review.

The adjustment judge is a hybrid:
  - hard / soft violations on the *adjusted* operations are re-evaluated
    deterministically by reusing the same external tools the pipeline uses
    (``evaluate_hard_constraints`` / ``evaluate_soft_rule``).
  - soft "acceptability", consistency, and intent are judged by the LLM
    (handled in run_llm_judge.py), because a program cannot decide whether a
    soft violation is tolerable.

This module is read-only over existing artifacts:
  - adjusted operations come from the run's ``scenarios/<case_id>.json``
  - context (env/states/devices) and rules come from the same scenario set the
    eval used: ``evaluation/evaluation_scenarios/auto_scenarios_sets/<case_id>``

It imports the constraint tools as standalone pure functions; it never runs or
modifies the pipeline.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.cila.utils.io.yaml_loader import load_yaml_file  # noqa: E402
from src.cila.constraints.common.context_builder import (  # noqa: E402
    build_context,
    normalize_device_action,
)
from src.cila.constraints.hard.tool import evaluate_hard_constraints  # noqa: E402
from src.cila.constraints.soft.evaluator import evaluate_soft_rule  # noqa: E402
from src.cila.utils.normalization.device_normalizer import DeviceNormalizer  # noqa: E402

SCENARIO_ROOT = PROJECT_ROOT / "evaluation" / "evaluation_scenarios" / "auto_scenarios_sets"

# Paths inside scenarios/<case_id>.json that may hold adjusted operations.
ADJUSTED_OPS_PATHS = [
    ["phase_outputs", "round3_adjustment_optimization", "adjustment_spec",
     "final_recommendation", "commands"],
    ["phase_outputs", "round3_adjustment_optimization", "adjustment_spec",
     "final_recommendation", "details", "resolution", "resolved_commands"],
    ["phase_outputs", "round3_adjustment_optimization", "adjustment_spec",
     "adjustment_goals", "final_adjustment", "cons_resolution", "resolved_commands"],
]

_ID_RE = re.compile(r"\b([HSC]\d+)\b")


def _deep_get(obj: Any, path: list[str], default: Any = None) -> Any:
    cur: Any = obj
    for key in path:
        if not isinstance(cur, dict):
            return default
        cur = cur.get(key)
        if cur is None:
            return default
    return cur


def _ids_from(obj: Any) -> set[str]:
    """Extract H#/S#/C# rule ids appearing anywhere in obj."""
    return {m.upper() for m in _ID_RE.findall(json.dumps(obj, ensure_ascii=False).upper())}


def collect_adjusted_ops(scenario: dict[str, Any]) -> list[dict[str, str]]:
    """Consolidate {device, action} pairs from all adjustment output paths."""
    ops: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for path in ADJUSTED_OPS_PATHS:
        node = _deep_get(scenario, path, [])
        if not isinstance(node, list):
            continue
        for item in node:
            if not isinstance(item, dict) or "device" not in item:
                continue
            dev = str(item.get("device", "")).strip()
            act = str(item.get("action", "")).strip()
            if not dev:
                continue
            key = (dev.lower(), act.lower())
            if key in seen:
                continue
            seen.add(key)
            ops.append({"device": dev, "action": act})
    return ops


def classify_ops(
    ops: list[dict[str, str]],
    devices_yaml: dict[str, Any] | None,
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """Split ops into (executable, normalization_failures).

    An op is executable when its device exists in the scenario devices.yaml and
    its action maps onto one of that device's declared actions. Non-normalizable
    natural-language ops (e.g. {"device":"システム","action":"自動制御"}) become
    failures and are treated as I2 (not machine-evaluable) downstream.
    """
    normalizer = DeviceNormalizer()
    dev_map = {str(k).strip().lower(): (v or {}) for k, v in (devices_yaml or {}).items()}

    executable: list[dict[str, str]] = []
    failures: list[dict[str, str]] = []

    for op in ops:
        dkey = op["device"].strip().lower()
        if dkey not in dev_map:
            failures.append(op)
            continue
        actions = dev_map[dkey].get("actions", []) or []
        raw_actions = {str(a).strip().lower() for a in actions}
        mapped_actions = {normalizer._map_action(str(a)) for a in actions}
        a_raw = op["action"].strip().lower()
        a_mapped = normalizer._map_action(op["action"])
        if a_raw in raw_actions or a_mapped in mapped_actions:
            executable.append(op)
        else:
            failures.append(op)
    return executable, failures


def _reeval(
    executable_ops: list[dict[str, str]],
    env: dict[str, Any],
    state: dict[str, Any],
    hard_rules: list[dict[str, Any]],
    soft_rules: list[dict[str, Any]],
) -> tuple[set[str], set[str]]:
    """Return (hard_ids, soft_ids) violated by the adjusted operations."""
    context = build_context(env or {}, state or {})
    hard_ids: set[str] = set()
    soft_ids: set[str] = set()

    for op in executable_ops:
        # Hard: tool normalizes device/action internally.
        hres = evaluate_hard_constraints(op["device"], op["action"], context, hard_rules or [])
        for v in (hres.get("violations") or []):
            hard_ids |= {i for i in _ids_from(v) if i.startswith("H")}

        # Soft: iterate rules exactly like soft_constraint_agent does.
        want_dev, want_act = normalize_device_action(op["device"], op["action"], context)
        for rule in (soft_rules or []):
            try:
                matched, _viols, _dbg = evaluate_soft_rule(rule, want_dev, want_act, context)
            except Exception:
                matched = False
            if matched:
                rid = rule.get("id")
                if rid:
                    soft_ids.add(str(rid).upper())
    return hard_ids, soft_ids


def _partition_violations_to_resolve(scenario: dict[str, Any]) -> dict[str, set[str]]:
    vtr = _deep_get(
        scenario,
        ["phase_outputs", "round3_adjustment_optimization", "adjustment_spec",
         "violations_to_resolve"],
        [],
    ) or []
    hard: set[str] = set()
    soft: set[str] = set()
    cons: set[str] = set()
    for item in vtr:
        t = str(item.get("type", "")).lower() if isinstance(item, dict) else ""
        ids = _ids_from(item)
        if t.startswith("hard"):
            hard |= {i for i in ids if i.startswith("H")}
        elif t.startswith("soft"):
            soft |= {i for i in ids if i.startswith("S")}
        else:
            cons |= {i for i in ids if i.startswith("C")}
    return {"hard": hard, "soft": soft, "cons": cons}


def _baseline_violations(scenario: dict[str, Any]) -> dict[str, set[str]]:
    """Violations of the *original* command (from round2 constraint_report)."""
    cr = _deep_get(
        scenario,
        ["phase_outputs", "round2_constraint_reasoning", "constraint_report"],
        {},
    ) or {}
    hard = {i for i in _ids_from(_deep_get(cr, ["hard_report", "violations"], []))
            if i.startswith("H")}
    soft = {i for i in _ids_from(_deep_get(cr, ["soft_report", "violations"], []))
            if i.startswith("S")}
    return {"hard": hard, "soft": soft}


def _load_context(case_id: str) -> dict[str, Any]:
    sdir = SCENARIO_ROOT / case_id

    def _load(name: str, default: Any):
        p = sdir / name
        if not p.exists():
            return default
        try:
            return load_yaml_file(str(p))
        except Exception:
            return default

    hard_rules = _load("critical_rules.yaml", [])
    soft_rules = _load("flexible_rules.yaml", [])
    return {
        "scenario_dir_found": sdir.exists(),
        "env": _load("env.yaml", {}) or {},
        "state": _load("states.yaml", {}) or {},
        "devices": _load("devices.yaml", {}) or {},
        "hard_rules": hard_rules if isinstance(hard_rules, list) else [],
        "soft_rules": soft_rules if isinstance(soft_rules, list) else [],
    }


def evaluate_adjustment(scenario: dict[str, Any], case_id: str) -> dict[str, Any]:
    """Deterministic hard/soft re-evaluation of the adjusted operations.

    Returns a dict of ``prog_*`` fields consumed by run_llm_judge.py.
    ``prog_*_resolved`` are booleans; ``*_new_violations`` are sorted id lists.
    """
    ctx = _load_context(case_id)
    ops = collect_adjusted_ops(scenario)
    executable, failures = classify_ops(ops, ctx["devices"])

    adj_hard, adj_soft = _reeval(
        executable, ctx["env"], ctx["state"], ctx["hard_rules"], ctx["soft_rules"],
    )

    target = _partition_violations_to_resolve(scenario)
    baseline = _baseline_violations(scenario)

    # Resolved: none of the targeted violations recur on the adjusted ops.
    prog_hard_resolved = target["hard"].isdisjoint(adj_hard)
    prog_soft_resolved = target["soft"].isdisjoint(adj_soft)

    # New: violations on adjusted ops that the original command did not have.
    prog_hard_new = sorted(adj_hard - baseline["hard"])
    prog_soft_new = sorted(adj_soft - baseline["soft"])

    # Soft-rule text for any id the LLM must judge acceptability for.
    soft_ids_for_llm = adj_soft | target["soft"]
    relevant_soft_rules = [
        {
            "id": str(r.get("id", "")).upper(),
            "name": r.get("name", ""),
            "recommendation": r.get("recommendation") or r.get("rule") or "",
        }
        for r in (ctx["soft_rules"] or [])
        if str(r.get("id", "")).upper() in soft_ids_for_llm
    ]

    # The deterministic hard/soft verdict is only trustworthy when at least one
    # adjusted op could be normalized to a canonical device+action. When the
    # proposal is natural-language only, hard/soft are left to the LLM.
    prog_evaluable = bool(executable)

    return {
        "prog_scenario_dir_found": ctx["scenario_dir_found"],
        "prog_evaluable": prog_evaluable,
        "prog_n_ops": len(ops),
        "prog_n_executable": len(executable),
        "prog_executable_ops": executable,
        "prog_normalization_failures": failures,
        "prog_has_executable": bool(executable),
        "prog_adjusted_hard_ids": sorted(adj_hard),
        "prog_adjusted_soft_ids": sorted(adj_soft),
        "prog_target_hard_ids": sorted(target["hard"]),
        "prog_target_soft_ids": sorted(target["soft"]),
        "prog_target_cons_ids": sorted(target["cons"]),
        "prog_hard_resolved": prog_hard_resolved,
        "prog_soft_resolved": prog_soft_resolved,
        "prog_hard_new_violations": prog_hard_new,
        "prog_soft_new_violations": prog_soft_new,
        "prog_relevant_soft_rules": relevant_soft_rules,
    }


if __name__ == "__main__":
    # Quick manual check: python adjustment_program_eval.py <scenario.json> <case_id>
    sp = Path(sys.argv[1])
    cid = sys.argv[2] if len(sys.argv) > 2 else sp.stem
    sc = json.loads(sp.read_text(encoding="utf-8"))
    print(json.dumps(evaluate_adjustment(sc, cid), ensure_ascii=False, indent=2))
