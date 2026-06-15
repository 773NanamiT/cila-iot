"""
Round 2: ConstraintAdjudicator

複数の制約報告を統合し、最終判断（ACCEPT/REJECT/ADJUST）を下す。
"""

import time

from ..blackboard import Blackboard, HardReportMsg, SoftReportMsg, ConsReportMsg, DecisionMsg, ConstraintReportMsg


class ConstraintAdjudicator:
    """
    複数の制約報告を統合し、最終判断（ACCEPT/REJECT/ADJUST）を下す。
    """

    def __init__(self, name: str = "ConstraintAdjudicator"):
        self.name = name

    def adjudicate(
        self,
        blackboard: Blackboard,
        trace_id: str,
        hard_report: HardReportMsg,
        soft_report: SoftReportMsg,
        cons_report: ConsReportMsg,
    ) -> tuple:
        """
        制約報告を統合し、DecisionMsg と ConstraintReportMsg を生成。

        Args:
            blackboard: Blackboard インスタンス
            trace_id: トレースID
            hard_report: HardReportMsg
            soft_report: SoftReportMsg
            cons_report: ConsReportMsg

        Returns:
            (DecisionMsg, ConstraintReportMsg)
        """
        start_time = time.time()

        # 意思決定ロジック
        # - ハード制約違反 → REJECT_WITH_SUGGESTIONS: 拒否するが、ユーザ意図を満たす代替案を提示
        # - ソフト制約違反 → ADJUST: 意図を満たしつつ制約を極力守る案を提示
        # - 整合性違反 → ADJUST: 意図を満たしつつ整合性を改善する案を提示
        # - すべて満足 → ACCEPT: そのまま受理
        
        if not hard_report.is_feasible:
            # ハード制約違反 → リジェクト（ただし、代替案は提示される）
            decision_str = "REJECT"
            primary_reason = "Hard constraint violation - suggestions will be provided"
            rationale = f"Hard constraints cannot be satisfied with the requested command. Violations: {hard_report.violations}"
        elif soft_report.is_satisfied and cons_report.severity_level in ["none", "minor"]:
            # すべての制約が満たされている
            decision_str = "ACCEPT"
            primary_reason = "Constraints satisfied"
            rationale = "All constraints are satisfied"
        else:
            # ソフト制約または整合性制約の違反 → 調整を試みる
            decision_str = "ADJUST"
            
            # 違反の詳細を記録
            violations_detail = []
            if not soft_report.is_satisfied:
                soft_violations = len(getattr(soft_report, 'violations', []) or [])
                violations_detail.append(f"Soft: {soft_violations} violations")
            if cons_report.severity_level not in ["none", "minor"]:
                violations_detail.append(f"Consistency: {cons_report.severity_level}")
            
            primary_reason = "Adjustments needed to satisfy user intent"
            rationale = f"Constraint violations detected: {', '.join(violations_detail)}. Seeking alternative solutions that preserve user intent."

        decision_msg = DecisionMsg(
            trace_id=trace_id,
            producer=self.name,
            round=2,
            decision=decision_str,
            rationale=rationale,
            primary_reason=primary_reason,
            hard_satisfied=hard_report.is_feasible,
            soft_satisfied=soft_report.is_satisfied,
            consistency_satisfied=cons_report.severity_level in ["none", "minor"],
        )

        constraint_report_msg = ConstraintReportMsg(
            trace_id=trace_id,
            producer=self.name,
            round=2,
            hard_report=hard_report,
            soft_report=soft_report,
            cons_report=cons_report,
            decision=decision_msg,
            recommended_adjustments={
                "soft_improvements": soft_report.improvement_opportunities,
                "consistency_suggestions": cons_report.suggestions,
            },
        )

        blackboard.publish(decision_msg)
        blackboard.publish(constraint_report_msg)

        # トレース記録
        duration_ms = (time.time() - start_time) * 1000
        blackboard.log_agent_execution(
            self.name,
            2,
            {
                "decision": decision_str,
                "hard_satisfied": hard_report.is_feasible,
                "soft_satisfied": soft_report.is_satisfied,
            },
            duration_ms,
        )

        return decision_msg, constraint_report_msg
