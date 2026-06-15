from __future__ import annotations
from pathlib import Path
from typing import List, Tuple
import os

# Helper: resolve prompt modules for consistency backends
# - LLM: zero-shot direct prompt
# - SRC: CoT-style src prompt
CONS_LLMDIR = "evaluation.prompts.consistency.prompt_direct"
CONS_SRC = "src.cila.constraints.consistency.prompt"


# 条件: (hard_soft_backend, cons_backend)
# hard_soft_backend
#   - LLM: direct zero-shot LLM inference
#   - SRC: src/tool-based inference
# cons_backend
#   - LLM: direct zero-shot prompt
#   - SRC: CoT prompt from src
BACKEND_CONDITIONS = {
    "A": ("LLM", "LLM"),  # hard/soft direct zero-shot, cons direct zero-shot
    "B": ("LLM", "SRC"),  # hard/soft direct zero-shot, cons CoT
    "C": ("SRC", "LLM"),  # hard/soft tool-based, cons direct zero-shot
    "D": ("SRC", "SRC"),  # hard/soft tool-based, cons CoT
}

def resolve_prompts(cons_backend: str) -> str:
    """
    整合性制約(consistency)用プロンプトモジュールを返す
    """
    if cons_backend.upper() == "LLM":
        return CONS_LLMDIR
    return CONS_SRC


def set_hard_backend(hard_backend: str):
    if hard_backend.upper() == "LLM":
        os.environ["CILA_HARD_BACKEND"] = "LLM"
    else:
        os.environ["CILA_HARD_BACKEND"] = "SRC"


def set_soft_backend(soft_backend: str):
    """Set soft constraint backend (LLM or SRC)."""
    if soft_backend.upper() == "LLM":
        os.environ["CILA_SOFT_BACKEND"] = "LLM"
    else:
        os.environ["CILA_SOFT_BACKEND"] = "SRC"


def set_cons_backend(cons_backend: str):
    """Set consistency backend (LLM or SRC)."""
    if cons_backend.upper() == "LLM":
        os.environ["CILA_CONS_BACKEND"] = "LLM"
    else:
        os.environ["CILA_CONS_BACKEND"] = "SRC"


def condition_label(hardsoft_backend: str, scons_backend: str, condition: str = None) -> str:
    
    base = f"hardsoft_{hardsoft_backend.lower()}__cons_{scons_backend.lower()}"
    if condition:
        return f"{condition}_{base}"
    return base
