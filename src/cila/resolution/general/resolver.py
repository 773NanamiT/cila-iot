# resolver.py

from .general_prompt_builder import build_general_prompt
from .general_fewshot_builder import get_general_fewshots
from .general_llm_client import call_general_llm
from .general_response_parser import parse_general_resolution_reply
from ...prompts.resolution_general import GENERAL_RESOLUTION_SYSTEM_PROMPT


def suggest_general_resolution(
    user_command,
    user_intent,
    conflict_reason,
    env,
    states,
    critical_rules,
    flexible_rules
):

    # --- ① プロンプト ---
    prompt = build_general_prompt(
        user_command, user_intent, conflict_reason, env, states, critical_rules, flexible_rules
    )

    # --- ② few-shot ---
    fewshots = get_general_fewshots()

    # --- ③ メッセージ構築 ---
    # システムプロンプトは prompts/resolution_general.py から使用
    messages = [
        {
            "role": "system",
            "content": GENERAL_RESOLUTION_SYSTEM_PROMPT
        },
        *fewshots,
        {"role": "user", "content": prompt}
    ]

    # --- ④ LLM 呼び出し ---
    print(f"\n[Resolver] Calling LLM for general resolution...")
    print(f"[Resolver] Prompt length: {len(prompt)} chars")
    print(f"[Resolver] Full prompt:\n{prompt}")
    reply = call_general_llm(messages)
    print(f"[Resolver] LLM reply received (length: {len(reply)} chars)")
    print(f"[Resolver] Full LLM reply:\n{reply}\n")

    # --- ⑤ パース処理 ---
    result = parse_general_resolution_reply(reply)
    print(f"[Resolver] Parse result: conflict={result.get('conflict')}, alternatives count={len(result.get('alternatives', []))}")
    return result

