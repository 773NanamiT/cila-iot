# general_llm_client.py

from ...utils.common.debug import debug_print
from ...utils.llm_adapter import call_llm


def call_general_llm(messages):
    """
    General Resolution 用の LLM 呼び出し。
    共通アダプタ経由で安定性（リトライ）を確保し、軽量モデルを使用。
    """
    debug_print("[LLM] General resolution 実行中")

    try:
        reply = call_llm(
            prompt=messages,
            model="gpt-4.1-nano",
            temperature=0.4,
            max_tokens=800,
            max_retries=2,
            retry_delay=1.0,
            verbose=False,
        )
        return reply.strip()
    except Exception as e:
        debug_print(f"[LLM] General resolution エラー: {e}")
        # 失敗時は空文字を返す（パーサ側がフォールバック処理）
        return ""
