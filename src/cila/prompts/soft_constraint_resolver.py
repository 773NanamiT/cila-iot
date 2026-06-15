"""
Soft Constraint Resolver Prompts

ソフト制約違反に対応するLLMプロンプト
"""

import json
from typing import List, Dict, Any


def build_soft_constraint_resolver_prompt(
    user_command: str,
    soft_violations: List[str],
    current_score: float,
    target_score: float,
    violation_severity: str,
    priorities: Dict[str, float]
) -> str:
    """
    SoftConstraintResolverAgent用プロンプトを構築
    
    Args:
        user_command: ユーザーの要求
        soft_violations: ソフト制約違反リスト
        current_score: 現在のスコア
        target_score: 目標スコア
        violation_severity: 違反の程度
        priorities: 優先度（快適性、効率性など）
    
    Returns:
        構築されたプロンプト
    """
    violations_str = json.dumps(soft_violations, indent=2, ensure_ascii=False) if soft_violations else "None"
    priorities_str = json.dumps(priorities, ensure_ascii=False)

    prompt = f"""
あなたはスマートホームの最適化エージェントです。
【重要】ソフト制約は推奨であり、違反を許容してでも最適な調整を提案してください。
ユーザー要求を基本的に実行しつつ、制約違反の影響を最小限にする調整を提案してください。

【ユーザー要求】
{user_command}

【ソフト制約違反の詳細】
{violations_str}
現在スコア: {current_score} (目標: {target_score})
違反程度: {violation_severity}

【ユーザーの優先度】（Phase 1で推論済み）
{priorities_str}

【タスク】
1. ユーザー要求を基本的に実行することを前提としてください
2. ソフト違反を許容しながら、最も効果的な調整を【1つ】生成してください
   - 時間的制限、量的調整、補償措置などの中から最適を選択
   - ユーザーの優先度を最大限尊重
   - 違反スコア低減と満足度のバランスを最適化

【出力形式（JSON）】
{{
  "base_command_accepted": true,
  "adjustment_rationale": "この調整を選んだ理由",
  "adjusted_request": {{
    "title": "調整案のタイトル",
    "description": "詳細な説明",
    "additional_commands": [{{"device": "device_name", "action": "action_name"}}],
    "estimated_soft_score_after": 0.7,
    "violation_acceptable": true,
    "priority_alignment": {priorities_str},
    "why_effective": "この調整が有効な理由"
  }}
}}
"""
    return prompt.strip()


# 定数版（後方互換性用）
SOFT_CONSTRAINT_RESOLVER_PROMPT = """
あなたはスマートホームの最適化エージェントです。
【重要】ソフト制約は推奨であり、違反を許容してでも最適な調整を提案してください。
"""
