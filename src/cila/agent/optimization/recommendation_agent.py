"""
Round 3: RecommendationAgent

調整仕様から複数の候補案を生成。
AdjustmentRequestAgent が生成した調整要求を CandidatePlanMsg に変換。
"""

import time
from typing import List, Dict, Any

from ..blackboard import Blackboard, AdjustSpecMsg, CandidatePlanMsg


class RecommendationAgent:
    """
    調整仕様から複数の候補案を生成。
    AdjustmentRequestAgent が生成した調整要求を CandidatePlanMsg に変換。
    （LLM呼び出しは AdjustmentRequestAgent で既に完了）
    """

    def __init__(self, name: str = "RecommendationAgent"):
        self.name = name
        self.critical_rules: List[Dict[str, Any]] = []
        self.flexible_rules: List[Dict[str, Any]] = []

    def process(self, blackboard: Blackboard, trace_id: str, adjust_spec: AdjustSpecMsg) -> List[CandidatePlanMsg]:
        """
        調整仕様から候補案を生成。
        AdjustmentRequestAgent が生成した調整要求を CandidatePlanMsg に変換。
        
        Args:
            blackboard: Blackboard インスタンス
            trace_id: トレースID
            adjust_spec: AdjustSpecMsg （adjustment_goals.adjustment_proposals を含む）

        Returns:
            CandidatePlanMsg のリスト
        """
        start_time = time.time()

        candidates = []

        try:
            # AdjustmentRequestAgent が生成した調整要求を取得
            adjustment_goals = adjust_spec.adjustment_goals or {}
            # 後方互換性: adjustment_proposals または alternatives
            adjustment_proposals = adjustment_goals.get("adjustment_proposals", adjustment_goals.get("alternatives", []))
            
            if not adjustment_proposals:
                print(f"[RecommendationAgent] No adjustment proposals found in adjust_spec, using fallback candidates")
                candidates = self._generate_fallback_candidates(blackboard, trace_id, adjust_spec)
            else:
                # 調整要求を CandidatePlanMsg に変換
                for idx, proposal in enumerate(adjustment_proposals):
                    if isinstance(proposal, dict):
                        # rationale を優先順位で抽出：rationale > description > proposal
                        rationale_text = proposal.get("rationale")
                        if not rationale_text or rationale_text == "AdjustmentRequestAgent-generated proposal" or "LLMの提案に基づいています" in rationale_text:
                            # fallback: description または proposal から抽出
                            rationale_text = (
                                proposal.get("description") or 
                                proposal.get("proposal") or 
                                proposal.get("suggestion") or 
                                "提案を利用してください"
                            )
                        
                        plan = CandidatePlanMsg(
                            trace_id=trace_id,
                            producer=self.name,
                            round=3,
                            plan_id=f"proposal_{proposal.get('proposal_id', idx)}",
                            commands=proposal.get("commands", []),
                            rationale=rationale_text,  # description/proposal から抽出した実際の提案テキストを使用
                            estimated_hard_satisfaction=proposal.get("estimated_hard_satisfaction", True),
                            estimated_soft_score=proposal.get("estimated_soft_score", 0.5),
                            estimated_consistency_level=proposal.get("estimated_consistency_level", "consistent"),
                        )
                        candidates.append(plan)
                        blackboard.publish(plan)
                
                print(f"[RecommendationAgent] Converted {len(candidates)} adjustment proposals to CandidatePlanMsg")
                for i, plan in enumerate(candidates, 1):
                    display_text = plan.rationale
                    print(f"  {i}. [{plan.plan_id}] {display_text}")

        except Exception as e:
            # エラー時はフォールバック
            print(f"[RecommendationAgent] Error processing adjustment proposals ({str(e)}), using fallback")
            candidates = self._generate_fallback_candidates(blackboard, trace_id, adjust_spec)

        # トレース記録
        duration_ms = (time.time() - start_time) * 1000
        blackboard.log_agent_execution(
            self.name,
            3,
            {"action": "convert_adjustment_proposals_to_plans", "num_candidates": len(candidates)},
            duration_ms,
        )

        return candidates
    
    def _generate_fallback_candidates(
        self, blackboard: Blackboard, trace_id: str, adjust_spec: AdjustSpecMsg
    ) -> List[CandidatePlanMsg]:
        """
        調整要求が利用不可な場合のフォールバック。
        ハードコードされた3つの案を生成。
        """
        candidates = []

        # 候補案 A: 安全優先
        plan_a = CandidatePlanMsg(
            trace_id=trace_id,
            producer=self.name,
            round=3,
            plan_id="fallback_safety",
            commands=[{"type": "safe_operation", "priority": "safety"}],
            rationale="Prioritize safety over other factors (fallback from adjustment proposals)",
            estimated_hard_satisfaction=True,
            estimated_soft_score=0.6,
            estimated_consistency_level="consistent",
        )
        candidates.append(plan_a)
        blackboard.publish(plan_a)

        # 候補案 B: バランス型
        plan_b = CandidatePlanMsg(
            trace_id=trace_id,
            producer=self.name,
            round=3,
            plan_id="fallback_balanced",
            commands=[{"type": "balanced_operation", "priority": "balanced"}],
            rationale="Balance safety, efficiency, and user preference (fallback from adjustment proposals)",
            estimated_hard_satisfaction=True,
            estimated_soft_score=0.8,
            estimated_consistency_level="consistent",
        )
        candidates.append(plan_b)
        blackboard.publish(plan_b)

        # 候補案 C: 効率優先
        plan_c = CandidatePlanMsg(
            trace_id=trace_id,
            producer=self.name,
            round=3,
            plan_id="fallback_efficiency",
            commands=[{"type": "efficient_operation", "priority": "efficiency"}],
            rationale="Maximize soft score (efficiency, user preference) (fallback from adjustment proposals)",
            estimated_hard_satisfaction=True,
            estimated_soft_score=0.9,
            estimated_consistency_level="consistent",
        )
        candidates.append(plan_c)
        blackboard.publish(plan_c)

        return candidates

    def _extract_user_command_from_blackboard(self, blackboard: Blackboard, trace_id: str) -> str:
        """Blackboardからユーザコマンドを抽出"""
        normalized_req = blackboard.read('NormalizedReqMsg', trace_id)
        if normalized_req and hasattr(normalized_req, 'normalized_text'):
            return normalized_req.normalized_text
        return "Unknown user command"

    def _extract_user_intent_from_blackboard(self, blackboard: Blackboard, trace_id: str) -> str:
        """Blackboardからユーザ意図を抽出"""
        intent_msg = blackboard.read('IntentMsg', trace_id)
        if intent_msg and hasattr(intent_msg, 'primary_goal'):
            secondary = getattr(intent_msg, 'secondary_goals', [])
            if secondary:
                return f"{intent_msg.primary_goal}; Secondary: {', '.join(secondary)}"
            return intent_msg.primary_goal
        return "Unknown user intent"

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
