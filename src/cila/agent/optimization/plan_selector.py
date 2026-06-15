"""
Round 3: PlanSelector

複数の最適化案から最良案を選択。
外部ツール resolution/combined の LLM ベース総合評価を利用。
RankerAgent を使用してフォールバックランキングを実行。
"""

import time
from typing import List, Dict, Any

from ..blackboard import Blackboard, CandidatePlanMsg, OptimizationIterationMsg, FinalCommandMsg, RationaleMsg
from ...resolution.combined.resolver import suggest_combined_resolution
from .ranker_agent import RankerAgent


class PlanSelector:
    """
    複数の最適化案から最良案を選択。
    LLMベースで複数案を総合的に評価して最適案を選択。
    LLM失敗時は RankerAgent によるフォールバックランキングを使用。
    """

    def __init__(
        self,
        name: str = "PlanSelector",
        *,
        hard_feasible_weight: float = 1.0,
        soft_score_weight: float = 0.5,
        consistency_penalty: float = 0.3,
        min_accept_score: float = 0.0,
    ):
        self.name = name
        self.min_accept_score = min_accept_score
        # RankerAgent をフォールバック用に初期化
        self.ranker = RankerAgent(
            name=f"{name}_Ranker",
            hard_feasible_weight=hard_feasible_weight,
            soft_score_weight=soft_score_weight,
            consistency_penalty=consistency_penalty,
        )

    def select(
        self,
        blackboard: Blackboard,
        trace_id: str,
        candidates: List[CandidatePlanMsg],
        iterations: List[OptimizationIterationMsg],
    ) -> tuple:
        """
        最良案を選択して FinalCommandMsg と RationaleMsg を生成。
        LLMベースで複数案を総合的に評価。

        Args:
            blackboard: Blackboard インスタンス
            trace_id: トレースID
            candidates: 候補案リスト
            iterations: 最適化反復リスト

        Returns:
            (FinalCommandMsg, RationaleMsg)
        """
        start_time = time.time()

        # Blackboardから必要な情報を抽出
        user_command = self._extract_user_command_from_blackboard(blackboard, trace_id)
        env = self._extract_environment_from_blackboard(blackboard, trace_id)
        states = self._extract_states_from_blackboard(blackboard, trace_id)

        # LLMベースで複数案を総合的に評価
        best_plan = None
        selection_rationale = ""
        llm_analysis = {}

        try:
            # 候補案情報をまとめて LLM に提示
            suggestions = [
                {
                    "plan_id": p.plan_id,
                    "commands": p.commands,
                    "rationale": p.rationale,
                    "estimated_soft_score": p.estimated_soft_score,
                    "estimated_hard_satisfaction": p.estimated_hard_satisfaction,
                }
                for p in candidates
            ]

            conflict = "Multiple candidate plans available"

            # LLM の統合評価を取得
            llm_analysis = suggest_combined_resolution(
                user_command=user_command,
                suggestions=suggestions,
                conflict=conflict,
                env=env,
                states=states,
            )

            # LLM の推奨案を取得
            if isinstance(llm_analysis, dict):
                selected_plan_id = llm_analysis.get("selected_plan_id", None)
                selection_rationale = llm_analysis.get("rationale", "")

                if selected_plan_id:
                    best_plan = next(
                        (p for p in candidates if p.plan_id == selected_plan_id), None
                    )

                # 互換対応: combined resolver が final_proposal を返す場合
                if best_plan is None and llm_analysis.get("final_proposal") is not None:
                    llm_final = llm_analysis.get("final_proposal")
                    llm_text = llm_final if isinstance(llm_final, str) else str(llm_final)

                    # 明示的な plan_id 記載があれば優先
                    hinted = next((p for p in candidates if p.plan_id in llm_text), None)
                    if hinted is not None:
                        best_plan = hinted
                    else:
                        # plan_id が無い場合は Ranker で候補を選び、LLM文を理由として保持
                        best_plan = self.ranker.get_best(candidates)

                    if not selection_rationale:
                        selection_rationale = llm_text

            if best_plan is None:
                raise ValueError("LLM did not select a valid plan")

        except Exception as e:
            # LLM呼び出し失敗時のフォールバック：RankerAgent を使用
            print(f"PlanSelector: LLM call failed ({str(e)}), using RankerAgent fallback")
            best_plan = self.ranker.get_best(candidates)
            selection_rationale = (
                f"RankerAgent fallback: weighted scoring (hard={self.ranker.hard_feasible_weight}, "
                f"soft={self.ranker.soft_score_weight}, consistency_penalty={self.ranker.consistency_penalty})"
            )

        final_command_msg = FinalCommandMsg(
            trace_id=trace_id,
            producer=self.name,
            round=3,
            commands=best_plan.commands,
            plan_id=best_plan.plan_id,
            selection_rationale=selection_rationale,
            confidence_in_solution=0.85,
        )

        rationale_msg = RationaleMsg(
            trace_id=trace_id,
            producer=self.name,
            round=3,
            full_explanation=f"Selected plan {best_plan.plan_id}: {best_plan.rationale}. LLM Analysis: {llm_analysis.get('full_analysis', '')}",
            key_decisions={"selected_plan": best_plan.plan_id, "reason": llm_analysis.get("key_reason", "")},
            trade_offs=llm_analysis.get("trade_offs", {"safety": "maintained", "efficiency": "optimized"}),
            alternative_considered=[p.plan_id for p in candidates if p.plan_id != best_plan.plan_id],
        )

        blackboard.publish(final_command_msg)
        blackboard.publish(rationale_msg)

        # トレース記録
        duration_ms = (time.time() - start_time) * 1000
        blackboard.log_agent_execution(
            self.name,
            3,
            {
                "action": "select_plan",
                "selected_plan_id": best_plan.plan_id,
                "confidence": final_command_msg.confidence_in_solution,
            },
            duration_ms,
        )

        return final_command_msg, rationale_msg

    def _extract_user_command_from_blackboard(self, blackboard: Blackboard, trace_id: str) -> str:
        """Blackboardからユーザコマンドを抽出"""
        normalized_req = blackboard.read('NormalizedReqMsg', trace_id)
        if normalized_req and hasattr(normalized_req, 'normalized_text'):
            return normalized_req.normalized_text
        return "Unknown user command"

    def _extract_environment_from_blackboard(self, blackboard: Blackboard, trace_id: str) -> Dict[str, Any]:
        """Blackboardから環境情報を抽出"""
        context_msg = blackboard.read('ContextMsg', trace_id)
        if context_msg and hasattr(context_msg, 'environment_state'):
            return dict(context_msg.environment_state)
        return {}

    def _extract_states_from_blackboard(self, blackboard: Blackboard, trace_id: str) -> Dict[str, Any]:
        """Blackboardから機器状態を抽出"""
        context_msg = blackboard.read('ContextMsg', trace_id)
        if context_msg and hasattr(context_msg, 'device_states'):
            return dict(context_msg.device_states)
        return {}
