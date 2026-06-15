"""Soft constraint evaluation tool.

This module exposes deterministic soft-constraint evaluation that can be
invoked by an LLM agent as an external tool.
"""

from typing import Any, Dict, List

from ..common.context_builder import normalize_device_action
from ...utils.interface.formatter import init_debug_info
from .evaluator import evaluate_soft_rule


def evaluate_soft_constraints(
    device: Any,
    action: str,
    context: Dict[str, Any],
    rules: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Evaluate soft constraints for a device/action pair.

    Args:
        device: Target device or a list of candidate commands.
        action: Requested action.
        context: Normalized environment/state context.
        rules: Soft constraint rules.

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
            result = evaluate_soft_constraints(
                candidate_device,
                candidate_action,
                normalized_context,
                rules,
            )
            candidate_results.append(result)
            if result.get("violated"):
                result["candidate_results"] = candidate_results
                return result
            last_result = result

        if last_result is not None:
            last_result["candidate_results"] = candidate_results
            return last_result

        return {
            "violated": False,
            "is_satisfied": True,
            "reason": "",
            "violations": [],
            "improvement_opportunities": [],
            "debug_info": init_debug_info("unknown", "unknown"),
            "evaluation_source": "tool",
        }

    want_dev, want_act = normalize_device_action(device, action, normalized_context)
    debug_info = init_debug_info(want_dev, want_act)
    violations: List[Dict[str, Any]] = []
    improvement_opportunities: List[Dict[str, Any]] = []

    if rules:
        for rule in rules:
            try:
                matched, rule_violations, rule_debug = evaluate_soft_rule(
                    rule,
                    want_dev,
                    want_act,
                    normalized_context,
                )
                debug_info["candidate_rules"].append(rule_debug)
                if matched:
                    rule_id = rule.get("id", "unknown")
                    rule_name = rule.get("name", "")
                    violation_entry = {
                        "type": "soft",
                        "rule_id": rule_id,
                        "rule_name": rule_name,
                        "description": rule.get("reason", "Soft constraint violated"),
                        "recommendation": rule.get("recommendation", ""),
                        "device": want_dev,
                        "action": want_act,
                        "matched_conditions": rule_violations,
                    }
                    violations.append(violation_entry)
                    improvement_opportunities.append(violation_entry)
            except Exception as error:
                violation_entry = {
                    "type": "evaluation_error",
                    "rule_id": rule.get("id", "unknown"),
                    "rule_name": rule.get("name", ""),
                    "description": f"Error evaluating rule: {error}",
                    "recommendation": rule.get("recommendation", ""),
                    "device": want_dev,
                    "action": want_act,
                }
                violations.append(violation_entry)
                improvement_opportunities.append(violation_entry)

        return {
            "violated": bool(violations),
            "is_satisfied": not bool(violations),
            "reason": violations[0]["description"] if violations else "",
            "violations": violations,
            "improvement_opportunities": improvement_opportunities,
            "debug_info": debug_info,
            "evaluation_source": "program_tool",
        }

    # ルール未設定時の簡易ヒューリスティック
    try:
        temperature = normalized_context.get("temperature_c")
        humidity = normalized_context.get("humidity_percent")
        brightness = normalized_context.get("brightness_lux")

        if want_dev == "heater" and want_act == "on" and isinstance(temperature, (int, float)) and temperature >= 28:
            violation = _build_heuristic_violation("S1", "High temperature makes heater unnecessary", want_dev, want_act)
            violations.append(violation)
            improvement_opportunities.append(violation)

        if want_dev == "humidifier" and want_act == "on" and isinstance(humidity, (int, float)) and humidity >= 75:
            violation = _build_heuristic_violation("S2", "High humidity makes humidifier undesirable", want_dev, want_act)
            violations.append(violation)
            improvement_opportunities.append(violation)

        if want_dev == "light" and want_act == "on" and isinstance(brightness, (int, float)) and brightness >= 700:
            violation = _build_heuristic_violation("S3", "Bright environment makes lighting less preferred", want_dev, want_act)
            violations.append(violation)
            improvement_opportunities.append(violation)
    except Exception as error:
        violation = {
            "type": "evaluation_error",
            "description": f"Error evaluating heuristic soft rules: {error}",
            "device": want_dev,
            "action": want_act,
        }
        violations.append(violation)
        improvement_opportunities.append(violation)

    return {
        "violated": bool(violations),
        "is_satisfied": not bool(violations),
        "reason": violations[0]["description"] if violations else "",
        "violations": violations,
        "improvement_opportunities": improvement_opportunities,
        "debug_info": debug_info,
        "evaluation_source": "heuristic_tool",
    }


def _build_heuristic_violation(rule_id: str, description: str, device: str, action: str) -> Dict[str, Any]:
    return {
        "type": "soft",
        "rule_id": rule_id,
        "description": description,
        "recommendation": "",
        "device": device,
        "action": action,
    }