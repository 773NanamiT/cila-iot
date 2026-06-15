# resolver.py

from .prompt_builder import build_combined_prompt
from .fewshot_builder import get_fewshot_examples
from .llm_client import call_combined_llm
import json
import ast


def _normalize_reply(reply):
    if reply is None:
        return ""
    if not isinstance(reply, str):
        return reply
    s = reply.strip()
    try:
        return json.loads(s)
    except Exception:
        pass
    try:
        return ast.literal_eval(s)
    except Exception:
        pass
    if s.startswith('"') and s.endswith('"'):
        return s[1:-1]
    return s


def suggest_combined_resolution(user_command, suggestions, conflict, env, states):
    """
    【外部 API】
    critical / flexible / consistency の複数調整要求を統合し、
    LLM により最適な一文提案を生成する。
    """

    # --- 1. プロンプト生成 ---
    prompt = build_combined_prompt(user_command, suggestions, conflict, env, states)

    # --- 2. Few-shot 取得 ---
    fewshots = get_fewshot_examples()

    # --- 3. メッセージ構築 ---
    messages = [
        {
            "role": "system",
            "content": (
                "あなたはスマート環境の統合アシスタントです。"
                "critical / flexible / conflict の提案を統合し、"
                "安全性・快適性・効率性のバランスが取れた最終提案を生成してください。"
            )
        },
        *fewshots,
        {"role": "user", "content": prompt}
    ]

    # --- 4. LLM呼び出し ---
    reply = call_combined_llm(messages)
    norm = _normalize_reply(reply)
    return {"final_proposal": norm}
