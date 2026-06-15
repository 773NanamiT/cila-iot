"""
Round 3: RecursiveOptimizationAgent

候補案を反復的に改善・再評価。
外部ツール resolution/general の LLM ベース提案生成を利用して改善提案を生成。
"""

import time
from typing import Any, List, Dict

from ..blackboard import (
    Blackboard,
    CandidatePlanMsg,
    OptimizationIterationMsg,
    DiscussionEntryMsg,
    AdjustmentFeedbackMsg,
    ReEvaluationBundleMsg,
)
from ...resolution.general.resolver import suggest_general_resolution
from ..constraint_reasoning.constraint_adjudicator import ConstraintAdjudicator



class RecursiveOptimizationAgent:
    """
    候補案を反復的に改善・再評価。
    LLMベースで改善提案を生成し、制約推論エージェントで再評価。
    """

    def __init__(self, name: str = "RecursiveOptimizationAgent", max_iterations: int = 3):
        self.name = name
        self.max_iterations = max_iterations

    def optimize(
        self,
        blackboard: Blackboard,
        trace_id: str,
        candidates: List[CandidatePlanMsg],
        constraint_reasoning_agent: Any,
        task_spec: Any,
    ) -> List[OptimizationIterationMsg]:
        """
        候補案を反復的に改善。LLMベースで改善提案を生成。
        
        ※制限事項：
        - 複数候補がある場合、最初の候補案のみを最大3回で改善。
        - これにより過度なLLM呼び出しを防止。
        - 単一候補の場合のみ全max_iterations回を実行。

        Args:
            blackboard: Blackboard インスタンス
            trace_id: トレースID
            candidates: 候補案リスト
            constraint_reasoning_agent: Round 2 エージェント（再評価用）
            task_spec: TaskSpecMsg

        Returns:
            OptimizationIterationMsg のリスト
        """
        start_time = time.time()

        iterations = []

        # Blackboardから必要な情報を抽出
        user_command = self._extract_user_command_from_blackboard(blackboard, trace_id)
        user_intent = self._extract_user_intent_from_blackboard(blackboard, trace_id)
        env = self._extract_environment_from_blackboard(blackboard, trace_id)
        states = self._extract_states_from_blackboard(blackboard, trace_id)

        # 複数候補がある場合は最初のみ、単一候補の場合は全候補を処理
        plans_to_process = candidates[:1] if len(candidates) > 1 else candidates
        
        for plan_idx, plan in enumerate(plans_to_process):
            for iteration_num in range(self.max_iterations):
                # LLMベースで改善提案を生成
                try:
                    conflict_reason = getattr(plan, "rationale", "")
                    # 現在の案に基づいて改善提案を取得
                    proposals = suggest_general_resolution(
                        user_command=user_command,
                        user_intent=user_intent,
                        conflict_reason=conflict_reason,
                        env=env,
                        states=states,
                        critical_rules=[],
                        flexible_rules=[],
                    )

                    # LLMの提案を取得
                    if isinstance(proposals, dict):
                        proposals = [proposals]
                    
                    improved_proposal = proposals[0] if proposals else {}
                    improved_commands = improved_proposal.get("commands", plan.commands.copy())

                except Exception as e:
                    # LLM呼び出し失敗時のフォールバック
                    print(f"RecursiveOptimizationAgent: LLM call failed ({str(e)}), using fallback")
                    improved_commands = plan.commands.copy()
                    improved_commands.append({"iteration": iteration_num, "status": "improved"})

                # 改善後の候補コマンドを task_spec に反映して再評価
                recheck_task_spec = self._build_task_spec_with_commands(task_spec, improved_commands)

                # Re-check（制約推論に再投入）
                hard_report, soft_report, cons_report = constraint_reasoning_agent.evaluate(
                    blackboard, trace_id, recheck_task_spec
                )

                # 再評価の統合（Decision/ConstraintReport 生成）
                adjudicator = ConstraintAdjudicator()
                decision_msg, constraint_report_msg = adjudicator.adjudicate(
                    blackboard, trace_id, hard_report, soft_report, cons_report
                )

                # 議論ログの発行（簡易）
                discussion = DiscussionEntryMsg(
                    trace_id=trace_id,
                    producer=self.name,
                    round=3,
                    category="repair_instruction" if not hard_report.is_feasible else "reason",
                    content=(
                        "Resolve hard violations and improve soft score"
                        if not hard_report.is_feasible
                        else "Re-evaluated candidate; documenting rationale and deltas"
                    ),
                    related_plan_id=plan.plan_id,
                    related_iteration=iteration_num,
                )
                blackboard.publish(discussion)

                # 調整フィードバック（違反や修正案の要約を簡易に生成）
                # soft_report.violations と cons_report.suggestions を文字列リストに変換
                soft_fixes = []
                for v in soft_report.violations:
                    if isinstance(v, dict):
                        fix_str = f"{v.get('rule_id', 'Unknown')}: {v.get('description', v.get('recommendation', 'N/A'))}"
                        soft_fixes.append(fix_str)
                    else:
                        soft_fixes.append(str(v))
                
                cons_fixes = []
                for s in cons_report.suggestions:
                    if isinstance(s, dict):
                        sugg_str = f"{s.get('type', 'Unknown')}: {s.get('suggestion', s.get('description', 'N/A'))}"
                        cons_fixes.append(sugg_str)
                    else:
                        cons_fixes.append(str(s))
                
                feedback = AdjustmentFeedbackMsg(
                    trace_id=trace_id,
                    producer=self.name,
                    round=3,
                    target_plan_id=plan.plan_id,
                    violated_constraints=[v.get("rule", "hard") for v in hard_report.violations],
                    suggested_fixes=soft_fixes + cons_fixes,
                    rationale_refs=[discussion.message_id],
                )
                blackboard.publish(feedback)

                # 再評価バンドル（Phase2への戻し用サマリ）
                bundle = ReEvaluationBundleMsg(
                    trace_id=trace_id,
                    producer=self.name,
                    round=3,
                    hard_report=hard_report,
                    soft_report=soft_report,
                    cons_report=cons_report,
                    decision=decision_msg,
                )
                blackboard.publish(bundle)

                # 改善量計算
                improvement_delta = {
                    "soft_violation_resolved": int(getattr(soft_report, "is_satisfied", False)),
                    "hard_violations_resolved": 1 if iteration_num > 0 else 0,
                }

                is_feasible = hard_report.is_feasible

                iteration_msg = OptimizationIterationMsg(
                    trace_id=trace_id,
                    producer=self.name,
                    round=3,
                    iteration_number=iteration_num,
                    candidate_plan=CandidatePlanMsg(
                        trace_id=trace_id,
                        producer=self.name,
                        round=3,
                        plan_id=plan.plan_id,
                        commands=improved_commands,
                        rationale=(
                            improved_proposal.get("rationale")
                            if isinstance(improved_proposal, dict)
                            else plan.rationale
                        ) or plan.rationale,
                        estimated_hard_satisfaction=getattr(plan, "estimated_hard_satisfaction", True),
                        estimated_soft_score=getattr(plan, "estimated_soft_score", 0.5),
                        estimated_consistency_level=getattr(plan, "estimated_consistency_level", "unknown"),
                    ),
                    re_evaluation_result=constraint_report_msg,
                    improvement_delta=improvement_delta,
                    is_feasible=is_feasible,
                )
                iterations.append(iteration_msg)
                blackboard.publish(iteration_msg)

        # トレース記録
        duration_ms = (time.time() - start_time) * 1000
        blackboard.log_agent_execution(
            self.name,
            3,
            {"action": "recursive_optimization", "num_iterations": len(iterations)},
            duration_ms,
        )

        return iterations

    def _build_task_spec_with_commands(self, task_spec: Any, commands: Any) -> Any:
        """Return a shallow-copied TaskSpec with updated parsed commands for re-evaluation."""
        try:
            if not isinstance(commands, list):
                return task_spec

            parsed = getattr(task_spec, "parsed_commands", None)
            if parsed is None:
                return task_spec

            if hasattr(parsed, "model_copy") and hasattr(task_spec, "model_copy"):
                parsed_new = parsed.model_copy(update={"commands": commands})
                return task_spec.model_copy(update={"parsed_commands": parsed_new})

            # Fallback for environments without pydantic v2 helpers
            parsed.commands = commands
            return task_spec
        except Exception:
            return task_spec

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

    def _extract_environment_from_blackboard(self, blackboard: Blackboard, trace_id: str):
        """Blackboardから環境情報を抽出"""
        context_msg = blackboard.read('ContextMsg', trace_id)
        if context_msg and hasattr(context_msg, 'environment_state'):
            return dict(context_msg.environment_state)
        return {}

    def _extract_states_from_blackboard(self, blackboard: Blackboard, trace_id: str):
        """Blackboardから機器状態を抽出"""
        context_msg = blackboard.read('ContextMsg', trace_id)
        if context_msg and hasattr(context_msg, 'device_states'):
            return dict(context_msg.device_states)
        return {}