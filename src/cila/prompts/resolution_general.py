"""
RecommendationAgent & RecursiveOptimizationAgent のプロンプト

制約違反を解決するための複数案生成プロンプト
"""


def build_general_resolution_prompt(
    user_command: str,
    user_intent: str,
    conflict_reason: str,
    env: dict,
    states: dict,
    critical_rules: list = None,
    flexible_rules: list = None
) -> str:
    """
    一般的な解決策提案用プロンプトを動的に生成

    Args:
        user_command: ユーザーコマンド
        user_intent: ユーザーの意図
        conflict_reason: 競合/制約違反の理由
        env: 環境情報
        states: 現在の状態
        critical_rules: ハード制約ルール
        flexible_rules: ソフト制約ルール

    Returns:
        フォーマット済みプロンプト文字列
    """
    import json

    rules_text = ""
    if critical_rules:
        rules_text += f"\n【ハード制約ルール】\n{json.dumps(critical_rules, ensure_ascii=False, indent=2)}"
    if flexible_rules:
        rules_text += f"\n【ソフト制約ルール】\n{json.dumps(flexible_rules, ensure_ascii=False, indent=2)}"

    prompt = f"""
あなたはスマート環境支援アシスタントです。

【ユーザーコマンド】
{user_command}

【ユーザー意図】
{user_intent}

【競合・制約違反の理由】
{conflict_reason}

【環境情報】
{json.dumps(env, ensure_ascii=False, indent=2)}

【現在の状態】
{json.dumps(states, ensure_ascii=False, indent=2)}
{rules_text}

【タスク】
上記の競合・制約違反を解決し、ユーザー意図を最大限尊重しつつ、
現実的な調整案を3-5個提案してください。

【非常に重要な指示】
必ず以下のJSON配列形式で出力してください。テキスト形式の説明は一切出力しないでください。
JSON配列の前後に説明文を付けないでください。

【出力は以下のJSON配列のみ】
[
    {{
        "proposal_id": 1,
        "title": "提案のタイトル",
        "description": "詳細な説明",
        "commands": [
            {{"device": "デバイス名", "action": "アクション", "value": 値}}
        ],
        "rationale": "この提案が効果的な理由",
        "estimated_hard_satisfaction": true,
        "estimated_soft_score": 0.8,
        "estimated_consistency_level": "consistent",
        "expected_effects": {{
            "user_intent_alignment": "ユーザー意図との適合度説明",
            "constraint_compliance": "制約への準拠状況説明",
            "side_effects": "予想される副作用"
        }}
    }},
    {{
        "proposal_id": 2,
        "title": "...",
        ...
    }}
]

【提案の各項目の説明】
1. **最小変更案**: 最小限の変更で制約を満足させる案
2. **バランス型案**: ユーザー意図と制約のバランスを取った案
3. **ユーザー意図優先案**: ユーザー意図を最大限尊重する案
4. その他創意的な案があれば追加

【重要な指示】
- 複数の異なるアプローチを提案してください
- 各案の妥当性を根拠付けてください
- ハード制約違反は絶対に避けてください
- ソフト制約はスコアで評価してください
- **出力は JSON配列のみです。説明文やテキストは出力しないでください。**
- JSON配列の前後に何も付けないでください。

【出力例】
[
    {{"proposal_id": 1, "title": "...", "description": "...", "commands": [...], "rationale": "...", "estimated_hard_satisfaction": true, "estimated_soft_score": 0.8, "estimated_consistency_level": "consistent", "expected_effects": {{"user_intent_alignment": "...", "constraint_compliance": "...", "side_effects": "..."}}}}
]
"""
    return prompt


def build_resolution_system_prompt() -> str:
    """
    Resolution用システムプロンプトを生成
    
    Returns:
        システムプロンプト文字列
    """
    return """
あなたはスマート環境支援アシスタントです。
ユーザーの制約違反を解決するための複数の調整案を提案するエキスパートです。

【極めて重要な指示】
回答は**必ずJSON配列形式**のみで提供してください。
テキスト形式や説明文は一切出力しないでください。
JSON配列の外側に何も出力しないでください（前置きや後置きなし）。

【出力形式】
[{"proposal_id": 1, ...}, {"proposal_id": 2, ...}]
のみを出力してください。
"""


# 後方互換性用定数
GENERAL_RESOLUTION_SYSTEM_PROMPT = build_resolution_system_prompt()


# Few-shotサンプル
GENERAL_RESOLUTION_FEWSHOT_EXAMPLES = [
    {
        "role": "user",
        "content": """
【ユーザーコマンド】
エアコンを28度に設定して

【ユーザー意図】
室内を温かく保つ

【競合・制約違反の理由】
冬季の高い温度設定はエネルギー効率が低い

【提案】
...
"""
    },
    {
        "role": "assistant",
        "content": """
[
    {
        "proposal_id": 1,
        "title": "エネルギー効率重視案",
        "description": "適切な温度設定でエネルギー効率を最大化",
        "commands": [
            {"device": "エアコン", "action": "set_temperature", "value": 24}
        ],
        "rationale": "24度は冬季の推奨温度であり、エネルギー効率と快適性のバランスが良い",
        "estimated_hard_satisfaction": true,
        "estimated_soft_score": 0.9,
        "estimated_consistency_level": "consistent",
        "expected_effects": {
            "user_intent_alignment": "室内を温かく保つ意図は満たすが、希望温度より低い",
            "constraint_compliance": "エネルギー効率制約を完全に満足",
            "side_effects": "ユーザーがやや涼しく感じる可能性"
        }
    },
    {
        "proposal_id": 2,
        "title": "ユーザー意図優先案",
        "description": "ユーザーの希望温度を尊重",
        "commands": [
            {"device": "エアコン", "action": "set_temperature", "value": 28}
        ],
        "rationale": "ユーザーの要求を完全に満たし、快適性を最優先",
        "estimated_hard_satisfaction": true,
        "estimated_soft_score": 0.5,
        "estimated_consistency_level": "consistent",
        "expected_effects": {
            "user_intent_alignment": "ユーザー意図を完全に満足",
            "constraint_compliance": "エネルギー効率制約に違反するが許容範囲",
            "side_effects": "電力消費が増加"
        }
    },
    {
        "proposal_id": 3,
        "title": "バランス型案",
        "description": "快適性とエネルギー効率のバランス",
        "commands": [
            {"device": "エアコン", "action": "set_temperature", "value": 26}
        ],
        "rationale": "26度は快適性とエネルギー効率の良好なバランスポイント",
        "estimated_hard_satisfaction": true,
        "estimated_soft_score": 0.75,
        "estimated_consistency_level": "consistent",
        "expected_effects": {
            "user_intent_alignment": "室内を温かく保つ意図をほぼ満たす",
            "constraint_compliance": "エネルギー効率制約を概ね満足",
            "side_effects": "最適な妥協点"
        }
    }
]
"""
    }
]
