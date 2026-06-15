"""
Round 1: ContextCollectorAgent

環境情報を収集（デバイス、権限、制約など）。
"""

import time
from typing import Any, Dict, Optional

from ..blackboard import Blackboard, ContextMsg


class ContextCollectorAgent:
    """
    環境情報を収集（デバイス、権限、制約など）。
    """

    def __init__(self, name: str = "ContextCollectorAgent"):
        self.name = name

    def process(
        self, blackboard: Blackboard, trace_id: str, env: Optional[Dict[str, Any]] = None, states: Optional[Dict[str, Any]] = None
    ) -> ContextMsg:
        """
        環境情報を収集。

        Args:
            blackboard: Blackboard インスタンス
            trace_id: トレースID
            env: 環境情報（オプション、デフォルトはダミー）

        Returns:
            ContextMsg
        """
        start_time = time.time()

        if env is None:
            env = {}
        if states is None:
            states = {}

        device_list = env.get("devices", {})
        # フラットなenvにも対応（tests/scenario/env.yaml 互換）
        environment_state = env.get("state", {})
        if not environment_state:
            environment_state = {
                k: v for k, v in env.items() if k not in ("devices", "permissions", "constraints", "state")
            }
        device_states = states
        user_permissions = env.get("permissions", [])
        constraints = env.get("constraints", {})

        msg = ContextMsg(
            trace_id=trace_id,
            producer=self.name,
            round=1,
            device_list=device_list,
            environment_state=environment_state,
            device_states=device_states,
            user_permissions=user_permissions,
            constraints=constraints,
        )

        blackboard.publish(msg)

        # トレース記録
        duration_ms = (time.time() - start_time) * 1000
        blackboard.log_agent_execution(self.name, 1, {"action": "collect_context"}, duration_ms)

        return msg
