"""
Hard Constraint Resolver Prompts

ハード制約違反に対応するLLMプロンプト
"""

import json
from typing import List, Dict, Any


def build_hard_constraint_resolver_prompt(
    user_command: str,
    hard_violations: List[str],
    violation_reason: str,
    primary_goal: str,
    priorities: Dict[str, float],
    secondary_goals: List[str]
) -> str:
    """
    HardConstraintResolverAgent用プロンプトを構築
    
    Args:
        user_command: ユーザーの要求
        hard_violations: ハード制約違反リスト
        violation_reason: 違反の理由
        primary_goal: ユーザーの主要目標
        priorities: 優先度（快適性、効率性など）
        secondary_goals: 副次的目標
    
    Returns:
        構築されたプロンプト
    """
    violations_str = json.dumps(hard_violations, indent=2, ensure_ascii=False) if hard_violations else "None"
    secondary_str = json.dumps(secondary_goals, ensure_ascii=False) if secondary_goals else "None"
    priorities_str = json.dumps(priorities, ensure_ascii=False)

    prompt = f"""
あなたはスマートホームの調整エージェントです。
【重要】ハード制約は決して違反してはいけません。安全性を最優先としながら、
ユーザーの真の意図を実現するための代替案を提案してください。

【ユーザー要求】
{user_command}

【ハード制約違反】
{violations_str}
理由: {violation_reason}

【ユーザーの本来の意図】（Phase 1で推論済み）
メインの目的: {primary_goal}
優先度: {priorities_str}
副次的目標: {secondary_str}

【タスク】
1. ユーザーの本来の意図を徹底分析
2. 要求が実行不可である理由を、ユーザーに納得させるように説明
3. 【最も効果的な代替案を1つ】生成してください
   - ハード制約は絶対に守る
   - ユーザーの主要意図の実現を最優先
   - 他の意図のバランスも考慮

【出力形式（JSON）】
{{
  "rejection_reason": "なぜこの要求は実行できないか（ユーザー視点での説明）",
  "intent_analysis": {{
    "primary_intent": "ユーザーの主要な意図の言い換え",
    "secondary_intents": ["副次的な意図1", "副次的な意図2"],
    "priority_alignment": {priorities_str}
  }},
  "best_alternative": {{
    "title": "推奨代替案のタイトル",
    "description": "詳細な説明（なぜこの案が最適か）",
    "commands": [{{"device": "device_name", "action": "action_name"}}],
    "intent_alignment_score": 0.85,
    "feasibility": true,
    "safety_level": "厳密に確保",
    "why_this_works": "この代替案がなぜ最適か（詳細）"
  }}
}}
"""
    return prompt.strip()


# 定数版（後方互換性用）
HARD_CONSTRAINT_RESOLVER_PROMPT = """
あなたはスマートホームの調整エージェントです。
【重要】ハード制約は決して違反してはいけません。
"""
