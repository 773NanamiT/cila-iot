"""
Round 1: UnderstandingAggregator

Round 1 の結果を集約し、TaskSpec を確定。
"""

import time

from ..blackboard import Blackboard, TaskSpecMsg


class UnderstandingAggregator:
    """
    Round 1 の結果を集約し、TaskSpec を確定。
    """

    def __init__(self, name: str = "UnderstandingAggregator"):
        self.name = name

    def process(self, blackboard: Blackboard, trace_id: str) -> TaskSpecMsg:
        """
        Round 1 の全結果を統合し TaskSpec を生成。

        Args:
            blackboard: Blackboard インスタンス
            trace_id: トレースID

        Returns:
            TaskSpecMsg
        """
        start_time = time.time()

        # すべての必要なメッセージを読む
        normalized_req = blackboard.read("NormalizedReqMsg", trace_id)
        context = blackboard.read("ContextMsg", trace_id)
        parsed_cmd = blackboard.read("ParsedCmdMsg", trace_id)
        intent = blackboard.read("IntentMsg", trace_id)

        # 整合性チェック
        consistency_check = {
            "normalized_present": normalized_req is not None,
            "context_present": context is not None,
            "parsed_commands_present": parsed_cmd is not None,
            "intent_present": intent is not None,
        }

        print(f"\n[UnderstandingAggregator] Consistency check: {consistency_check}")
        
        readiness = all(consistency_check.values())

        msg = TaskSpecMsg(
            trace_id=trace_id,
            producer=self.name,
            round=1,
            normalized_request=normalized_req,
            parsed_commands=parsed_cmd,
            intent=intent,
            context=context,
            consistency_check=consistency_check,
            readiness_to_evaluate=readiness,
        )

        blackboard.publish(msg)

        # トレース記録
        duration_ms = (time.time() - start_time) * 1000
        blackboard.log_agent_execution(
            self.name, 1, {"action": "aggregate_understanding", "readiness": readiness}, duration_ms
        )

        return msg
