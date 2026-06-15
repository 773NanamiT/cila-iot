"""
LLM-direct backend for soft constraint (flexible) detection.
Used when CILA_SOFT_BACKEND=LLM in ablation evaluation.
"""
import os
import json
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

from evaluation.prompts.soft.prompt_direct import make_prompt


def detect_soft_via_llm(device, action, env, state, rules):
    """Return dict with keys: conflict(bool), reason(str)."""
    # ハード制約と同じ引数構造に統一
    prompt, error = make_prompt(device, action, env, state, rules)
    if error:
        return {"conflict": False, "reason": error}

    response = client.chat.completions.create(
        model="gpt-4.1-nano",
        messages=[
            {"role": "system", "content": "あなたはスマートホームのソフト制約判定専門家です。"},
            {"role": "user", "content": prompt},
        ],
        temperature=0.3,
    )

    reply = response.choices[0].message.content.strip()

    # Parse: if contains "違反していない" -> no conflict
    conflict = "違反していない" not in reply
    return {
        "conflict": conflict,
        "reason": reply,
    }
