"""
LLM-direct backend for hard constraint detection.
Used when CILA_HARD_BACKEND=LLM in ablation evaluation.
"""
import os
import json
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Import prompt template
from evaluation.prompts.hard.prompt_direct import make_prompt


def detect_hard_via_llm(device, action, env, states, critical_rules):
    """
    LLM-direct backend for hard constraint detection.
    Returns dict: {"conflict": bool, "reason": str}
    """
    prompt, error = make_prompt(device, action, env, states, critical_rules)
    if error:
        return {"conflict": False, "reason": error}
    
    # Call LLM
    response = client.chat.completions.create(
        model="gpt-4.1-nano",
        messages=[
            {"role": "system", "content": "あなたはスマートホームのハード制約判定専門家です。"},
            {"role": "user", "content": prompt}
        ],
        temperature=0.3
    )
    
    reply = response.choices[0].message.content.strip()
    
    # Parse JSON response
    try:
        result = json.loads(reply)
        return {
            "conflict": result.get("conflict", False),
            "reason": result.get("reason", "")
        }
    except json.JSONDecodeError:
        # Fallback: search for conflict indicators
        conflict = "true" in reply.lower() or "違反" in reply
        return {
            "conflict": conflict,
            "reason": reply
        }
