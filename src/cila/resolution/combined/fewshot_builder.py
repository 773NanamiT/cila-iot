# fewshot_builder.py
"""
統合提案用 few-shot サンプル
"""

def get_fewshot_examples():
    """
    Combined Resolution 用の few-shot メッセージを返す。
    他の LLM モジュールと統一した形式（list[message]）で提供。
    """
    return [
        {
            "role": "user",
            "content": (
                "ユーザ命令: 外出中に冷房をつけておいて\n"
                "提案:\n"
                "- [critical] 帰宅後に自動で冷房を再開します\n"
                "- [flexible] 室温が上昇したら自動で冷房をオンにします\n"
                "- [conflict] 冷房を控えめにし、除湿を優先します\n"
                "環境情報: 温度28℃, 外出中\n"
                "→ 最終提案を一文で出力してください。"
            )
        },
        {
            "role": "assistant",
            "content": "帰宅後に冷房を自動で再開し、省エネと安全性を両立します。"
        },
        {
            "role": "user",
            "content": (
                "ユーザ命令: 夜に照明を明るくして\n"
                "提案:\n"
                "- [critical] 22時以降は照明を暗めにします\n"
                "- [flexible] 間接照明を利用します\n"
                "- [conflict] 明るさを50%に調整します\n"
                "→ 最終提案を一文で出力してください。"
            )
        },
        {
            "role": "assistant",
            "content": "夜間は間接照明を使用して落ち着いた明るさにします。"
        }
    ]
