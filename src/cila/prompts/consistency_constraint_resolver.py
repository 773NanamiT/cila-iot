"""
Consistency Constraint Resolver Prompts

整合性制約に対応するLLMプロンプト
"""

import json
from typing import List, Dict, Any


def build_consistency_constraint_resolver_prompt(
    user_command: str,
    inconsistencies: List[str],
    root_causes: List[str],
    current_commands: List[Dict[str, Any]],
    user_intent: Dict[str, str]
) -> str:
    """
    ConsistencyConstraintResolverAgent用プロンプトを構築
    
    Args:
        user_command: ユーザーの要求
        inconsistencies: 検出された矛盾のリスト
        root_causes: 矛盾の根本原因
        current_commands: 現在のコマンド列
        user_intent: ユーザーの意図（Phase 1で推論済み）
    
    Returns:
        構築されたプロンプト
    """
    inconsistencies_str = json.dumps(inconsistencies, indent=2, ensure_ascii=False) if inconsistencies else "None"
    root_causes_str = json.dumps(root_causes, indent=2, ensure_ascii=False) if root_causes else "None"
    commands_str = json.dumps(current_commands, indent=2, ensure_ascii=False) if current_commands else "[]"
    intent_str = json.dumps(user_intent, ensure_ascii=False)

    prompt = f"""
あなたはスマートホームの矛盾検出・解消エージェントです。
ユーザー要求内の矛盾を完全に解消する方法を【1つ】提案してください。

【ユーザー要求】
{user_command}

【検出された矛盾】
{inconsistencies_str}

【矛盾の根本原因】
{root_causes_str}

【現在のコマンド列】
{commands_str}

【ユーザーの意図】（Phase 1で推論済み）
{intent_str}

【タスク】
1. ユーザーの本来の意図を尊重してください
2. 矛盾を完全に解消する【最適な1つの案】を生成してください
   - 矛盾の根本原因に対する根治的な解決
   - ユーザーの意図を最大限維持
   - 実装可能性を確保
3. 解決策の論理的な根拠を明確に述べてください

【出力形式（JSON）】
{{
  "has_inconsistencies": true or false,
  "inconsistencies_detected": [{{"inconsistency": "内容", "root_cause": "原因", "severity": "critical or moderate or low"}}],
  "best_resolution": {{
    "title": "解決策のタイトル",
    "description": "詳細説明",
    "resolved_commands": [{{"device": "device_name", "action": "action_name"}}],
    "why_this_resolves": "なぜこれで矛盾が解消されるか",
    "maintains_user_intent": true or false,
    "user_intent_alignment": {intent_str},
    "implementation_feasibility": "high or medium or low"
  }}
}}
"""
    return prompt.strip()


# 定数版（後方互換性用）
CONSISTENCY_CONSTRAINT_RESOLVER_PROMPT = """
あなたはスマートホームの矛盾検出・解消エージェントです。
ユーザー要求内の矛盾を完全に解消する方法を【1つ】提案してください。
"""
