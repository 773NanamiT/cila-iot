# detector.py

import pathlib

from ...utils.common.debug import debug_print
from ...utils.prompt import _load_prompt_function
from ...utils.io import load_yaml_file
from ...prompts.consistency_constraint import build_consistency_constraint_prompt

from .llm_client import call_llm_for_conflict_type
from .parser import parse_conflict_type_response

BASE_DIR = pathlib.Path(__file__).resolve().parents[4]   # v4_cila_iot まで戻る
CONFIG_DIR = BASE_DIR / "src" / "cila" / "config"

conflict_types_path = CONFIG_DIR / "conflict_types.yaml"

def detect_conflict_by_type(
    user_command,
    env,
    states,
    flexible_rules,
    prompt_module=None
):
    """
    LLM による競合分類のメインAPI：
        - プロンプト関数ロード
        - YAMLカテゴリ読み込み
        - LLM実行
        - 応答のパース
    
    Returns:
        dict: 簡潔版（summary）を返し、詳細版（full）はログで別途保存
              {
                "type": "C1|C2|C3|該当なし",
                "conflict": True/False,
                "step5_synthesis": "...",
                "__full__": {...}  # 詳細版（内部用）
              }
    """

    # --- プロンプト関数ロード ---
    if prompt_module:
        import importlib
        prompt_mod = importlib.import_module(prompt_module)
        make_prompt = getattr(prompt_mod, "make_prompt")
        debug_print(f"\n[ConflictClassifier] 使用プロンプト: {make_prompt.__module__}")
    else:
        # prompts/consistency_constraint.py の関数を使用
        make_prompt = build_consistency_constraint_prompt
        debug_print(f"\n[ConflictClassifier] 使用プロンプト: prompts.consistency_constraint.build_consistency_constraint_prompt")

    # --- カテゴリ情報（conflict_types.yaml）読み込み ---
    conflict_types = load_yaml_file(str(conflict_types_path))

    # --- プロンプト生成 ---
    prompt = make_prompt(user_command, env, states, flexible_rules, conflict_types)

    # --- LLM呼び出し ---
    reply = call_llm_for_conflict_type(prompt)

    # --- 応答パース（詳細版と簡潔版を取得） ---
    parsed = parse_conflict_type_response(reply)
    full = parsed.get("full", {})
    summary = parsed.get("summary", {})

    # conflict フラグはパーサの最終値を優先し、欠落時のみtypeから補完
    t = full.get("type", "")
    has_conflict = full.get("conflict")
    if not isinstance(has_conflict, bool):
        has_conflict = t not in ["該当なし", "none", "None", ""]
    
    # 簡潔版を返却（ターミナル表示用）
    result = {
        "type": summary.get("type", "該当なし"),
        "step5_synthesis": summary.get("step5_synthesis", ""),
        "conflict": has_conflict,
        "__full__": full,  # 内部用：詳細版を含める
        "__prompt__": prompt,
        "__raw_reply__": reply,
    }
    
    return result

