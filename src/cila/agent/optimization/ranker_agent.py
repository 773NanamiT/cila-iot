"""
RankerAgent

複数の候補案に対してランキングスコアを計算。
ハード制約・ソフトスコア・整合性を重み付けして評価。
"""

from typing import List, Dict
from ..blackboard import CandidatePlanMsg


class RankerAgent:
    """
    候補案にランキングスコアを付与。
    ハード制約満足度、ソフト制約スコア、整合性レベルを加重評価。
    """

    def __init__(
        self,
        name: str = "RankerAgent",
        *,
        hard_feasible_weight: float = 1.0,
        soft_score_weight: float = 0.5,
        consistency_penalty: float = 0.3,
    ):
        """
        Args:
            name: エージェント名
            hard_feasible_weight: ハード制約満足度の重み
            soft_score_weight: ソフトスコアの重み
            consistency_penalty: 整合性違反時のペナルティ
        """
        self.name = name
        self.hard_feasible_weight = hard_feasible_weight
        self.soft_score_weight = soft_score_weight
        self.consistency_penalty = consistency_penalty

    def rank(self, candidates: List[CandidatePlanMsg]) -> List[tuple[CandidatePlanMsg, float]]:
        """
        候補案リストをランキングスコアで評価。

        Args:
            candidates: 候補案リスト

        Returns:
            [(CandidatePlanMsg, score), ...] スコア降順
        """
        scored = [(plan, self._calculate_score(plan)) for plan in candidates]
        # スコア降順でソート
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored

    def _calculate_score(self, plan: CandidatePlanMsg) -> float:
        """
        候補案の総合スコアを計算。

        スコア = (ハード制約満足度 × hard_weight) + (ソフトスコア × soft_weight) - 整合性ペナルティ

        Args:
            plan: 候補案

        Returns:
            総合スコア
        """
        # ハード制約: 満足=1.0, 違反=0.0
        hard = 1.0 if getattr(plan, "estimated_hard_satisfaction", True) else 0.0

        # ソフトスコア: 0.0~1.0 の範囲
        soft = float(getattr(plan, "estimated_soft_score", 0.0))

        # 整合性レベル: unknown/consistent/minor_issue/major_issue
        cons = getattr(plan, "estimated_consistency_level", "unknown")
        cons_pen = self._get_consistency_penalty(cons)

        # 加重スコアを計算
        score = (
            hard * self.hard_feasible_weight
            + soft * self.soft_score_weight
            - cons_pen
        )

        return score

    def _get_consistency_penalty(self, consistency_level: str) -> float:
        """
        整合性レベルに応じたペナルティを返す。

        Args:
            consistency_level: "unknown" | "consistent" | "minor_issue" | "major_issue"

        Returns:
            ペナルティ値
        """
        penalties = {
            "unknown": 0.0,
            "consistent": 0.0,
            "minor_issue": self.consistency_penalty * 0.5,
            "major_issue": self.consistency_penalty,
        }
        return penalties.get(consistency_level, 0.0)

    def get_best(self, candidates: List[CandidatePlanMsg]) -> CandidatePlanMsg:
        """
        最高スコアの候補案を返す。

        Args:
            candidates: 候補案リスト

        Returns:
            最高スコアの候補案
        """
        ranked = self.rank(candidates)
        if not ranked:
            raise ValueError("No candidates to rank")
        return ranked[0][0]  # 最上位の plan を返す
