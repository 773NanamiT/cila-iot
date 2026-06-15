
import os
from typing import Any, Dict, List
from ..common.context_builder import build_context, normalize_device_action
from .tool import evaluate_soft_constraints
from ..common.response_builder import (
        build_conflict_response,
        build_no_conflict_response,
    )
from ...utils.interface.formatter import init_debug_info

def detect_flexible_conflict(
    device: str,
    action: str,
    env: Dict[str, Any],
    state: Dict[str, Any],
    rules: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    柔軟ルールとの衝突をチェックする
    
    CILA_SOFT_BACKEND=LLM の場合はLLMダイレクト判定を使用（アブレーション評価用）
    """
    # Check backend flag for ablation evaluation
    # env override > presence of API key > SRC fallback
    env_backend = os.getenv("CILA_SOFT_BACKEND")
    if env_backend:
        soft_backend = env_backend.upper()
    elif os.getenv("OPENAI_API_KEY"):
        soft_backend = "LLM"
    else:
        soft_backend = "SRC"
    if soft_backend == "LLM":
        try:
            from evaluation.cli.ablation.soft_llm_client import detect_soft_via_llm
            return detect_soft_via_llm(device, action, env, state, rules)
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
            evaluation = evaluate_soft_constraints(dev, act, context, rules or [])
            if evaluation.get("violated"):
                return build_conflict_response(
                    {
                        "device": dev,
                        "action": act,
                        "reason": evaluation.get("reason", ""),
                    },
                    evaluation.get("violations", []),
                    evaluation.get("debug_info", {}),
                )
            last_no_conflict = build_no_conflict_response(evaluation.get("debug_info", {}))
        return last_no_conflict or build_no_conflict_response({})
    else:
        context = build_context(env, state)
        want_dev, want_act = normalize_device_action(device, action, context)
        evaluation = evaluate_soft_constraints(want_dev, want_act, context, rules or [])
        if evaluation.get("violated"):
            return build_conflict_response(
                {
                    "device": device,
                    "action": action,
                    "reason": evaluation.get("reason", ""),
                },
                evaluation.get("violations", []),
                evaluation.get("debug_info", {}),
            )
        return build_no_conflict_response(evaluation.get("debug_info", {}))

