# detector.py
"""重要ルール違反検出モジュール (Critical Constraints)
"""

import os
from typing import Any, Dict, List

from ..common.context_builder import build_context, normalize_device_action
from .tool import evaluate_hard_constraints
from ..common.response_builder import (
    build_conflict_response,
    build_no_conflict_response,
)


def detect_critical_conflict(
    device: str,
    action: str,
    env: Dict[str, Any],
    state: Dict[str, Any],
    rules: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    重要ルールとの衝突をチェックする
    
    CILA_HARD_BACKEND=LLM の場合はLLMダイレクト判定を使用（アブレーション評価用）
    """
    # Check backend flag for ablation evaluation
    hard_backend = os.getenv("CILA_HARD_BACKEND", "SRC").upper()
    if hard_backend == "LLM":
        try:
            from evaluation.cli.ablation.hard_llm_client import detect_hard_via_llm
            return detect_hard_via_llm(device, action, env, state, rules)
        except ImportError:
            # Fallback to src if evaluation module not available
            pass
    
    # Standard src-based detection
    if isinstance(device, list):
        last_no_conflict = None
        for cand in device:
            dev = cand.get("device")
            act = cand.get("action")
            context = build_context(env, state)
            evaluation = evaluate_hard_constraints(dev, act, context, rules or [])
            if evaluation.get("conflict"):
                return build_conflict_response(
                    {
                        "device": dev,
                        "action": act,
                        "reason": evaluation.get("reason", ""),
                    },
                    evaluation.get("matched_conditions", []),
                    evaluation.get("debug_info", {}),
                )
            last_no_conflict = build_no_conflict_response(evaluation.get("debug_info", {}))
        return last_no_conflict or build_no_conflict_response({})
    else:
        context = build_context(env, state)
        want_dev, want_act = normalize_device_action(device, action, context)
        evaluation = evaluate_hard_constraints(want_dev, want_act, context, rules or [])
        if evaluation.get("conflict"):
            return build_conflict_response(
                {
                    "device": device,
                    "action": action,
                    "reason": evaluation.get("reason", ""),
                },
                evaluation.get("matched_conditions", []),
                evaluation.get("debug_info", {}),
            )
        return build_no_conflict_response(evaluation.get("debug_info", {}))
