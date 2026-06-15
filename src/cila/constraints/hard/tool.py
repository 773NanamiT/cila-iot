"""Hard constraint evaluation tool.

This module exposes the deterministic program part that an LLM agent can call
as an external tool.
"""

from __future__ import annotations

from typing import Any, Dict, List

from ..common.context_builder import normalize_device_action
from ...utils.interface.formatter import init_debug_info
from .evaluator import evaluate_rule


def evaluate_hard_constraints(
    device: Any,
    action: str,
    context: Dict[str, Any],
    rules: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Evaluate hard constraints for a device/action pair.

    Args:
        device: Target device or a list of candidate commands.
        action: Requested action.
        context: Normalized environment/state context.
        rules: Hard constraint rules.

    Returns:
        JSON-serializable evaluation result.
    """
    normalized_context = dict(context or {})

    if isinstance(device, list):
        candidate_results = []
        last_result = None
        for candidate in device:
            candidate_device = candidate.get("device")
            candidate_action = candidate.get("action")
            result = evaluate_hard_constraints(
                candidate_device,
                candidate_action,
                normalized_context,
                rules,
            )
            candidate_results.append(result)
            if result.get("conflict"):
                result["candidate_results"] = candidate_results
                return result
            last_result = result

        if last_result is not None:
            last_result["candidate_results"] = candidate_results
            return last_result

        return {
            "conflict": False,
            "is_feasible": True,
            "reason": "",
            "matched_rule": None,
            "matched_conditions": [],
            "violations": [],
            "severity_scores": {},
            "debug_info": init_debug_info("unknown", "unknown"),
            "evaluation_source": "tool",
        }

    want_dev, want_act = normalize_device_action(device, action, normalized_context)
    debug_info = init_debug_info(want_dev, want_act)
    violations: List[Dict[str, Any]] = []
    severity_scores: Dict[str, float] = {}
    matched_conditions: List[Dict[str, Any]] = []
    matched_rule: Dict[str, Any] | None = None

    if rules:
        for rule in rules:
            try:
                matched, rule_violations, rule_debug = evaluate_rule(
                    rule,
                    want_dev,
                    want_act,
                    normalized_context,
                )
                debug_info["candidate_rules"].append(rule_debug)
                if matched:
                    rule_id = rule.get("id", "unknown")
                    rule_reason = rule.get("reason", "Hard constraint violated")
                    violation_entry = {
                        "type": "hard",
                        "rule": rule_id,
                        "description": rule_reason,
                        "device": want_dev,
                        "action": want_act,
                        "matched_conditions": rule_violations,
                    }
                    violations.append(violation_entry)
                    severity_scores[rule_id] = 1.0
                    if not matched_conditions:
                        matched_conditions = rule_violations
                        matched_rule = {
                            "device": rule.get("device"),
                            "action": rule.get("action"),
                        }
            except Exception as error:
                violation_entry = {
                    "type": "evaluation_error",
                    "description": f"Error evaluating rule: {error}",
                    "device": want_dev,
                    "action": want_act,
                }
                violations.append(violation_entry)

        return {
            "conflict": bool(violations),
            "is_feasible": not bool(violations),
            "reason": violations[0]["description"] if violations else "",
            "matched_rule": matched_rule,
            "matched_conditions": matched_conditions,
            "violations": violations,
            "severity_scores": severity_scores,
            "debug_info": debug_info,
            "evaluation_source": "program_tool",
        }

    try:
        privacy = bool(normalized_context.get("privacy_mode"))
        fire_alarm = bool(normalized_context.get("fire_alarm"))
        wind = normalized_context.get("outdoor_wind")
        wind_val = float(wind) if wind is not None else 0.0

        if privacy and want_dev == "camera" and want_act in ("on", "use"):
            violations.append(_build_heuristic_violation("H1", "Privacy mode prohibits camera usage", want_dev, want_act))

        if privacy and want_dev == "microphone" and want_act in ("on", "use"):
            violations.append(_build_heuristic_violation("H2", "Privacy mode prohibits microphone usage", want_dev, want_act))

        if fire_alarm and want_dev == "door_lock" and want_act in ("lock", "close"):
            violations.append(_build_heuristic_violation("H3", "Fire alarm prohibits locking the door", want_dev, want_act))

        if wind_val >= 10 and want_dev == "window" and want_act == "open":
            violations.append(_build_heuristic_violation("H5", "High wind prohibits opening the window", want_dev, want_act))
    except Exception as error:
        violations.append({
            "type": "evaluation_error",
            "description": f"Error evaluating heuristic hard rules: {error}",
            "device": want_dev,
            "action": want_act,
        })

    return {
        "conflict": bool(violations),
        "is_feasible": not bool(violations),
        "reason": violations[0]["description"] if violations else "",
        "matched_rule": matched_rule,
        "matched_conditions": matched_conditions,
        "violations": violations,
        "severity_scores": severity_scores,
        "debug_info": debug_info,
        "evaluation_source": "heuristic_tool",
    }


def _build_heuristic_violation(rule_id: str, description: str, device: str, action: str) -> Dict[str, Any]:
    return {
        "type": "hard",
        "rule": rule_id,
        "description": description,
        "device": device,
        "action": action,
    }