"""
Round 1: UserRequestAgent

ユーザーの元々のリクエストを正規化・曖昧解消。
"""

import time
from datetime import datetime

from ..blackboard import Blackboard, NormalizedReqMsg


class UserRequestAgent:
    """
    ユーザーの元々のリクエストを正規化・曖昧解消。
    """

    def __init__(self, name: str = "UserRequestAgent"):
        self.name = name

    def process(self, blackboard: Blackboard, trace_id: str, request: str) -> NormalizedReqMsg:
        """
        リクエストを正規化。

        Args:
            blackboard: Blackboard インスタンス
            trace_id: トレースID
            request: ユーザーの生リクエスト

        Returns:
            NormalizedReqMsg
        """
        start_time = time.time()

        # 簡易的な正規化ロジック（本来はLLMを使う）
        normalized_text = request.strip()
        clarifications = {}
        detected_prohibitions = []

        # 簡単な曖昧解消の例
        if "must not" in normalized_text or "cannot" in normalized_text or "禁止" in normalized_text:
            detected_prohibitions.append("Contains prohibition")

        msg = NormalizedReqMsg(
            trace_id=trace_id,
            producer=self.name,
            round=1,
            normalized_text=normalized_text,
            clarifications=clarifications,
            detected_prohibitions=detected_prohibitions,
        )

        blackboard.publish(msg)

        # トレース記録
        duration_ms = (time.time() - start_time) * 1000
        blackboard.log_agent_execution(
            self.name, 1, {"action": "normalize_request"}, duration_ms
        )

        return msg
