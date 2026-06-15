# prompt_builder.py
"""
複数制約群の調整要求を統合するためのプロンプト生成
"""

def build_combined_prompt(user_command, suggestions, conflict, env, states):
    """
    suggestions: [
        {"source": "hard", "proposal": "...", "reason": "..."},
        {"source": "soft", "proposal": "...", "reason": "..."},
        {"source": "consistency", ...}
    ]
    """

    return f"""
元のユーザ命令:
  {user_command}

提案の一覧:
  {suggestions}

競合情報:
  {conflict}

環境情報:
  {env}

デバイス状態:
  {states}

これら全てを考慮し、
『安全性・快適性・効率性のバランスをとった最終提案』を
一文で返してください。
""".strip()
