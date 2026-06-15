# response_builder.py
"""detect_xxx が返す統一レスポンス"""

from typing import Any, Dict, List


def build_conflict_response(
    rule: Dict[str, Any],
    matched_conditions: List[Dict[str, Any]],
    debug_info: Dict[str, Any]
) -> Dict[str, Any]:
    return {
        "conflict": True,
        "reason": rule.get("reason", ""),
        "matched_rule": {
            "device": rule.get("device"),
            "action": rule.get("action"),
        },
        "matched_conditions": matched_conditions,
        "debug_info": debug_info,
    }


def build_no_conflict_response(
    debug_info: Dict[str, Any]
) -> Dict[str, Any]:
    return {
        "conflict": False,
        "reason": "",
        "matched_rule": None,
        "matched_conditions": [],
        "debug_info": debug_info,
    }
