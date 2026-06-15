"""
ConsConstraintAgent のプロンプト

複数の制約間の整合性を検証するためのプロンプト
"""


def build_consistency_constraint_prompt(
    user_command: str,
    env: dict,
    states: dict,
    flexible_rules: list,
    conflict_types: dict
) -> str:
    """
    整合性制約検証用プロンプトを動的に生成

    Args:
        user_command: ユーザーコマンド
        env: 環境情報
        states: 現在の状態
        flexible_rules: ソフト制約ルール
        conflict_types: 競合タイプ定義

    Returns:
        フォーマット済みプロンプト文字列
    """
    import json

    prompt = f"""
あなたはスマートホーム制御システムの整合性検証エージェントです。

【ユーザーコマンド】
{user_command}

【環境情報】
{json.dumps(env, ensure_ascii=False, indent=2)}

【現在の状態】
{json.dumps(states, ensure_ascii=False, indent=2)}

【適用可能なソフト制約ルール】
{json.dumps(flexible_rules, ensure_ascii=False, indent=2)}

【競合タイプ定義】
{json.dumps(conflict_types, ensure_ascii=False, indent=2)}

【タスク】
上記のコマンドと環境・状態の組み合わせにおいて、**ステップバイステップで考えて**以下を判定してください：

**Step 1: コマンド理解**
- ユーザーコマンドが何を意図しているか分析
- 影響を受けるデバイスと実行されるアクションを列挙

**Step 2: 状態遷移の追跡**
- コマンド実行前の各デバイスの状態を確認
- コマンド実行後にどう変化するかを予測
- 時系列順に状態遷移を記述

**Step 3: ルール照合**
- 定義された各ソフト制約ルールを1つずつチェック
- 各ルールの条件が満たされているか検証
- 違反があれば具体的にどのルールがどう違反しているか記述

**Step 4: 競合検出**
- 定義された競合タイプ（C1/C2/C3）のそれぞれについて当てはまるか判定
- 複数デバイス間の矛盾や相互作用を分析
- 特にC3（Indirect Environment Impact Conflict）では環境変数間の依存関係に注目
- 該当する競合タイプがあればその根拠を明示

**Step 5: 最終判定**
- 上記のステップを総合して整合性の有無を判断
- 整合性が保たれていない場合、どの競合タイプに該当するか特定
- 判定の根拠を詳細に説明
- 競合がある場合は是正提案を生成

【JSON応答形式】
{{
    "chain_of_thought": {{
        "step1_command_understanding": "コマンド理解の内容",
        "step2_state_transitions": [
            {{"device": "...", "before": "...", "after": "...", "reason": "..."}}
        ],
        "step3_rule_checking": [
            {{"rule_id": "...", "satisfied": true/false, "explanation": "..."}}
        ],
        "step4_conflict_analysis": {{
            "C1_direct_conflict": {{"applicable": true/false, "reason": "..."}},
            "C2_indirect_conflict": {{"applicable": true/false, "reason": "..."}},
            "C3_state_inconsistency": {{"applicable": true/false, "reason": "..."}}
        }},
        "step5_synthesis": "総合的な判断理由"
    }},
    "type": "競合タイプ（C1/C2/C3/該当なし）",
    "conflict": true/false,
    "reasoning": "判定の根拠を詳細に記述",
    "violated_rules": ["rule_id1", "rule_id2"],
    "recommendations": "競合がある場合は是正提案"
}}

【重要な指示】
- 必ず各ステップを順番に考え、chain_of_thoughtフィールドに記録してください
- 推論の飛躍を避け、論理的に一歩ずつ進めてください
- 不確実な場合は「不明」と明示し、その理由を説明してください
- 最終判定は推論プロセスに基づいて導出してください
- **環境変数間の依存関係を必ず考慮してください**：
  * 窓/ドアの開閉 → 外気流入 → 温度・湿度への影響
  * エアコン/暖房/加湿器/除湿器 → 環境制御の目標
  * 両者が同時に存在する場合、制御の不安定化や非効率化が発生しないか検討
"""
    return prompt


def build_consistency_constraint_system_prompt() -> str:
    """
    ConsConstraintAgent用システムプロンプトを生成
    
    Returns:
        システムプロンプト文字列
    """
    return """
あなたはスマートホームの整合性検証専門家です。
複数の制約間の矛盾や競合を正確に検出し、簡潔かつ論理的に判定してください。
"""


# 後方互換性用定数
CONSISTENCY_CONSTRAINT_PROMPT = """
あなたはスマートホーム制御システムの整合性検証エージェントです。
複数の制約間の矛盾や競合を正確に検出してください。
"""

CONSISTENCY_CONSTRAINT_SYSTEM_PROMPT = build_consistency_constraint_system_prompt()
