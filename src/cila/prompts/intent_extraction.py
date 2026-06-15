"""
IntentExtractorAgent のプロンプト

ユーザーリクエストから根本的な意図を抽出するためのプロンプト
"""

# 後方互換性用定数
INTENT_EXTRACTION_PROMPT = """
あなたはIoT制御システムのインテリジェント意図分析エージェントです。
ユーザーリクエストから意図を抽出してください。
"""


def build_intent_extraction_prompt(user_request: str) -> str:
    """
    IntentExtractorAgent用プロンプトを生成

    Args:
        user_request: ユーザーのリクエスト文字列

    Returns:
        フォーマット済みプロンプト文字列
    """
    prompt = f"""
あなたはIoT制御システムのインテリジェント意図分析エージェントです。

【タスク】
ユーザーのリクエストを分析し、以下の情報を抽出してください：
- 主目標（primary goal）
- 副目標（secondary goals）
- 優先度スコア（priorities）
- リクエストに含まれる制約条件（constraints）

【ユーザーリクエスト】
{user_request}

【抽出対象情報】

1. primary_goal: ユーザーの主要な目標を1文で記述
     例：「カメラで部屋の監視を開始する」「室内の湿度を下げる」

2. secondary_goals: 副次的な目標があれば列挙（リストで複数指定可能）
     例：[「エネルギー効率を考慮する」,「騒音を最小化する」]

3. priorities: 以下の5つの観点について、0.0-1.0の優先度スコアを付与
     - comfort（快適性）: ユーザーの快適性・利便性の重視度
     - energy_efficiency（エネルギー効率）: 省エネの重視度
     - safety（安全性）: 安全確保の重視度
     - convenience（利便性）: 操作の手軽さの重視度
     - privacy（プライバシー）: プライバシー保護の重視度

4. constraints_from_intent: ユーザーが明示的に述べた制約条件
     例：{{"max_noise_level": "minimal", "privacy_mode": true}}

【JSON応答形式】
{{
    "primary_goal": "...",
    "secondary_goals": ["...", "..."],
    "priorities": {{
        "comfort": 0.0-1.0,
        "energy_efficiency": 0.0-1.0,
        "safety": 0.0-1.0,
        "convenience": 0.0-1.0,
        "privacy": 0.0-1.0
    }},
    "constraints_from_intent": {{}}
}}

【分析のヒント】
- 「プライバシーモード」や「安全第一」という表現に注意
- 時間帯や環境に応じた優先度変化を考慮
- 日本語の敬語や丁寧さは優先度スコアに反映しない
"""
    return prompt
