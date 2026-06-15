from __future__ import annotations

"""Thread-local LLM token usage tracker for eval/runtime diagnostics."""

import threading
from typing import Any


_LOCAL = threading.local()


def _init_state() -> None:
    if not hasattr(_LOCAL, "state"):
        _LOCAL.state = {
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
            "call_count": 0,
            "by_model": {},
        }


def reset_usage_tracker() -> None:
    _LOCAL.state = {
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "total_tokens": 0,
        "call_count": 0,
        "by_model": {},
    }


def add_usage(model: str | None, prompt_tokens: int, completion_tokens: int, total_tokens: int) -> None:
    _init_state()
    state = _LOCAL.state
    p = int(prompt_tokens or 0)
    c = int(completion_tokens or 0)
    t = int(total_tokens or 0)
    if t == 0 and (p > 0 or c > 0):
        t = p + c

    state["prompt_tokens"] += p
    state["completion_tokens"] += c
    state["total_tokens"] += t
    state["call_count"] += 1

    model_key = str(model or "unknown")
    by_model = state["by_model"]
    model_state = by_model.get(model_key)
    if not isinstance(model_state, dict):
        model_state = {
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
            "call_count": 0,
        }
        by_model[model_key] = model_state

    model_state["prompt_tokens"] += p
    model_state["completion_tokens"] += c
    model_state["total_tokens"] += t
    model_state["call_count"] += 1


def snapshot_usage_tracker() -> dict[str, Any]:
    _init_state()
    state = _LOCAL.state
    by_model = {}
    for key, value in state.get("by_model", {}).items():
        by_model[str(key)] = {
            "prompt_tokens": int(value.get("prompt_tokens", 0)),
            "completion_tokens": int(value.get("completion_tokens", 0)),
            "total_tokens": int(value.get("total_tokens", 0)),
            "call_count": int(value.get("call_count", 0)),
        }
    return {
        "prompt_tokens": int(state.get("prompt_tokens", 0)),
        "completion_tokens": int(state.get("completion_tokens", 0)),
        "total_tokens": int(state.get("total_tokens", 0)),
        "call_count": int(state.get("call_count", 0)),
        "by_model": by_model,
    }

