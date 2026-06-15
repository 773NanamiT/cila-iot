"""
LLM-direct backend for consistency conflict classification.
Used when CILA_CONS_BACKEND=LLM in ablation evaluation.
"""
import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

from evaluation.prompts.consistency.prompt_direct import make_prompt


def detect_consistency_via_llm(user_command, env, states, flexible_rules, conflict_types):
    """Return dict with keys: type(str), reason(str), conflict(bool)."""
    prompt, error = make_prompt(user_command, env, states, flexible_rules, conflict_types)
    if error:
        return {"type": "該当なし", "reason": error, "conflict": False}

    response = client.chat.completions.create(
        model="gpt-4.1-nano",
        messages=[
            {"role": "system", "content": "あなたはスマートホームの整合性競合を判定する専門家です。"},
            {"role": "user", "content": prompt},
        ],
        temperature=0.3,
    )

    reply = response.choices[0].message.content.strip()

    # Expect lines starting with "競合タイプ:" and "理由:"; fall back if absent
    conflict = True
    ctype = ""
    reason = ""
    for line in reply.splitlines():
        if line.startswith("競合タイプ:"):
            ctype = line.replace("競合タイプ:", "").strip()
        elif line.startswith("理由:"):
            reason = line.replace("理由:", "").strip()

    if not ctype:
        ctype = "該当なし"
        reason = reason or reply
        conflict = False
    elif ctype in ("該当なし", "none", "None", "なし", "ナシ"):
        conflict = False

    return {
        "type": ctype,
        "reason": reason,
        "conflict": conflict,
    }
