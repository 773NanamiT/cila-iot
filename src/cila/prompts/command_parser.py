"""
CommandParserAgent のプロンプト

ユーザーのコマンドをデバイス・アクション・値に解析するためのプロンプト
"""

# シンプルなプロンプト定数（後方互換性）
COMMAND_PARSER_PROMPT = """
あなたはIoT制御システムのコマンドパーサーエージェントです。
ユーザーの自然言語コマンドを構造化データに変換してください。
"""


def build_command_parser_prompt(user_command: str, device_list_text: str) -> str:
    """
    CommandParserAgent用プロンプトを動的に生成

    Args:
        user_command: ユーザーのコマンド文字列
        device_list_text: 利用可能なデバイスのリスト（テキスト形式）

    Returns:
        フォーマット済みプロンプト文字列
    """
    prompt = f"""
あなたはIoT制御システムのコマンドパーサーエージェントです。
ユーザーの自然言語コマンドを構造化データに変換してください。

【ユーザーコマンド】
{user_command}

【タスク】
上記のユーザーコマンドを分析し、以下の情報を抽出してください：

【抽出対象情報】
複数のデバイスと複数のアクションを検出してください。

1. devices: 制御対象のデバイスのリスト
     例：["camera", "light"] または ["camera"]（単数でもリスト形式）

2. actions: 実行するアクションのリスト
     例：["on", "zoom_max"] または ["on"]（単数でもリスト形式）

3. device_action_map: デバイスとアクションのマッピング
     例：{{"camera": ["on", "zoom_max"], "light": ["on"]}}

4. primary_intent: ユーザーの主要な意図を簡潔に記述

5. confidence: 抽出の確実性を0.0-1.0で示してください

【デバイス一覧】
{device_list_text}

【JSON応答形式】
{{{{
    "devices": ["device1", "device2", ...],
    "actions": ["action1", "action2", ...],
    "device_action_map": {{{{
        "device1": ["action1", "action2"],
        "device2": ["action3"]
    }}}},
    "primary_intent": "...",
    "confidence": 0.0-1.0
}}}}

【重要な注意事項】
- 複数デバイスが含まれる場合は、すべて検出してください
- 1つのデバイスに複数のアクションがある場合は、すべてリスト化してください
- 日本語の自然な表現から意図を正確に解釈してください
- 不確実な場合は confidence を低めに設定してください
"""
    return prompt
