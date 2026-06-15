"""
HeuristicRecommendationAgent

LLMに依存せず、ヒューリスティックな複数候補を素早く生成する提案者。
フェーズA: 競争的生成のためのセカンダリ提案者として利用。
"""

import time
from typing import List

from ..blackboard import Blackboard, AdjustSpecMsg, CandidatePlanMsg


class HeuristicRecommendationAgent:
    """
    ヒューリスティックベースの推奨案を生成するエージェント。
    LLM不使用のため、高速かつコストフリーで候補を供給できる。
    """

    def __init__(self, name: str = "HeuristicRecommendationAgent"):
        self.name = name

    def process(self, blackboard: Blackboard, trace_id: str, adjust_spec: AdjustSpecMsg) -> List[CandidatePlanMsg]:
        start = time.time()

        candidates: List[CandidatePlanMsg] = []

        # 候補案 H1: 安全優先（制約満足を最重視）
        h1 = CandidatePlanMsg(
            trace_id=trace_id,
            producer=self.name,
            round=3,
            commands=[{"type": "heuristic_safe", "priority": "safety"}],
            rationale="Heuristic: prioritize hard-constraint satisfaction",
            estimated_hard_satisfaction=True,
            estimated_soft_score=0.65,
            estimated_consistency_level="consistent",
        )
        candidates.append(h1)
        blackboard.publish(h1)

        # 候補案 H2: バランス型（安全と快適性のバランス）
        h2 = CandidatePlanMsg(
            trace_id=trace_id,
            producer=self.name,
            round=3,
            commands=[{"type": "heuristic_balanced", "priority": "balanced"}],
            rationale="Heuristic: balance safety, comfort, efficiency",
            estimated_hard_satisfaction=True,
            estimated_soft_score=0.75,
            estimated_consistency_level="consistent",
        )
        candidates.append(h2)
        blackboard.publish(h2)

        # 候補案 H3: 快適性優先（ソフトスコア重視）
        h3 = CandidatePlanMsg(
            trace_id=trace_id,
            producer=self.name,
            round=3,
            commands=[{"type": "heuristic_comfort", "priority": "comfort"}],
            rationale="Heuristic: maximize soft score while staying feasible",
            estimated_hard_satisfaction=True,
            estimated_soft_score=0.85,
            estimated_consistency_level="consistent",
        )
        candidates.append(h3)
        blackboard.publish(h3)

        # トレース
        duration_ms = (time.time() - start) * 1000
        blackboard.log_agent_execution(
            self.name,
            3,
            {"action": "heuristic_candidates", "num_candidates": len(candidates)},
            duration_ms,
        )

        return candidates
