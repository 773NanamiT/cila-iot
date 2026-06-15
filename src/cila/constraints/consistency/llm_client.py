# llm_client.py

import os

from ...utils.common.debug import debug_print
from ...utils.llm_adapter import call_llm


def call_llm_for_conflict_type(prompt) -> str:
    """
    競合分類専用の LLM 呼び出し層。
    - gpt-4.1-nano を利用（コストと安定性を重視）。
    - プロンプトが空なら安全側のデフォルトを返す。
    - タプル (prompt_text, error_msg) にも対応。
    """

    # タプル形式の場合、第1要素を取得
    if isinstance(prompt, tuple):
        prompt = prompt[0]

    # プロンプト検証
    if not prompt or prompt.strip() == "":
        debug_print("[LLM] ⚠️ プロンプトが空です。競合分類をスキップします。")
        return "競合タイプ: 該当なし\n理由: ルール定義がありません。"

    debug_print("[LLM呼び出し] conflict type classification 実行")

    try:
        max_tokens = int(os.getenv("CILA_CONS_MAX_TOKENS", "1200"))
        reply = call_llm(
            prompt=[
                {
                    "role": "system",
                    "content": "あなたはスマートホームの競合分類専門家です。競合タイプと簡潔な理由のみを日本語で返してください。",
                },
                {"role": "user", "content": prompt},
            ],
            model="gpt-4.1-nano",
            temperature=0.3,
            max_tokens=max_tokens,
            verbose=False,
        )
        return reply.strip()
    except Exception as e:
        debug_print(f"[LLM] エラー: {e}")
        # エラー発生時もデフォルト値を返す
        return "競合タイプ: 該当なし\n理由: LLM 呼び出しエラーが発生しました。"
