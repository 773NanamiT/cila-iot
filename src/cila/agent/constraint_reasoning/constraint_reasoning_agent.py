"""
Round 2: ConstraintReasoningAgent

Constraint Reasoning の調停役。
TaskSpecMsg を fan-out して、複数エージェントを並列実行（または逐次実行）。
"""

import time
from typing import Any

from ..blackboard import Blackboard, HardReportMsg, SoftReportMsg, ConsReportMsg, TaskSpecMsg
from .hard_constraint_agent import HardConstraintAgent
from .soft_constraint_agent import SoftConstraintAgent
from .cons_constraint_agent import ConsConstraintAgent


class ConstraintReasoningAgent:
    """
    Constraint Reasoning の調停役。
    TaskSpecMsg を fan-out して、複数エージェントを並列実行（または逐次実行）。
    """

    def __init__(self, name: str = "ConstraintReasoningAgent", multi_device_mode: str = "first_only"):
        self.name = name
        self.multi_device_mode = multi_device_mode
        self.hard_agent = HardConstraintAgent("HardConstraintAgent", multi_device_mode=multi_device_mode)
        self.soft_agent = SoftConstraintAgent("SoftConstraintAgent", multi_device_mode=multi_device_mode)
        self.cons_agent = ConsConstraintAgent("ConsConstraintAgent")

    def evaluate(self, blackboard: Blackboard, trace_id: str, task_spec: TaskSpecMsg) -> tuple:
        """
        制約推論を実行。複数エージェントの結果を返す。

        Args:
            blackboard: Blackboard インスタンス
            trace_id: トレースID
            task_spec: TaskSpecMsg

        Returns:
            (HardReportMsg, SoftReportMsg, ConsReportMsg)
        """
        start_time = time.time()

        # 各エージェントを fan-out（実装上は逐次）
        print(f"\n[ConstraintReasoningAgent] Starting evaluation...")

        hard_report = self._run_agent(
            blackboard,
            trace_id,
            self.hard_agent,
            lambda: self.hard_agent.evaluate(blackboard, trace_id, task_spec),
            self._build_hard_error_report,
        )

        soft_report = self._run_agent(
            blackboard,
            trace_id,
            self.soft_agent,
            lambda: self.soft_agent.evaluate(blackboard, trace_id, task_spec),
            self._build_soft_error_report,
        )

        cons_report = self._run_agent(
            blackboard,
            trace_id,
            self.cons_agent,
            lambda: self.cons_agent.evaluate(blackboard, trace_id, task_spec),
            self._build_cons_error_report,
        )

        # 判定結果サマリーを表示
        print(f"\n[ConstraintReasoningAgent] Evaluation Summary:")
        print(f"  Hard Constraints: {'✓ Feasible' if hard_report.is_feasible else '✗ Violated'}")
        if hard_report.violations:
            for i, v in enumerate(hard_report.violations, 1):
                desc = v.get('description', v.get('reason', 'N/A'))
                print(f"    {i}. {desc}")
        
        print(f"  Soft Constraints: {'✓ Satisfied' if soft_report.is_satisfied else '⚠ Violated'}")
        if soft_report.violations:
            for i, v in enumerate(soft_report.violations, 1):
                desc = v.get('description', v.get('reason', 'N/A'))
                print(f"    {i}. {desc}")
        
        print(f"  Consistency: {cons_report.severity_level}")
        if cons_report.inconsistencies:
            for i, issue in enumerate(cons_report.inconsistencies, 1):
                desc = issue.get('description', 'N/A')
                print(f"    {i}. [{issue.get('type', '?')}] {desc}")

        # トレース記録（オーケストレータ視点）
        duration_ms = (time.time() - start_time) * 1000
        blackboard.log_agent_execution(
            self.name,
            2,
            {
                "action": "fan-out_constraint_evaluation",
                "hard_feasible": getattr(hard_report, "is_feasible", None),
                "soft_satisfied": getattr(soft_report, "is_satisfied", None),
                "cons_severity": getattr(cons_report, "severity_level", None),
            },
            duration_ms,
        )

        return hard_report, soft_report, cons_report

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _run_agent(self, blackboard: Blackboard, trace_id: str, agent: Any, eval_fn, error_report_builder):
        """Run a constraint agent and always log its execution.

        Ensures downstream steps (adjudication/tests) see hard/soft/cons reports
        even if an agent raises.
        """
        started_at = time.time()
        status = "ok"
        error_msg = None

        try:
            report = eval_fn()
        except Exception as e:
            status = "error"
            error_msg = str(e)
            report = error_report_builder(trace_id, agent.name, e)
            # Publish fallback so adjudicator can proceed
            blackboard.publish(report)

        duration_ms = (time.time() - started_at) * 1000
        log_details = {"status": status}
        if error_msg:
            log_details["error"] = error_msg
        log_details.update(self._summarize_report(report))

        blackboard.log_agent_execution(agent.name, 2, log_details, duration_ms)
        return report

    def _summarize_report(self, report: Any) -> dict:
        """Extract lightweight status fields for trace logging."""
        summary = {}
        if isinstance(report, HardReportMsg):
            summary["is_feasible"] = report.is_feasible
            summary["violations"] = len(getattr(report, "violations", []) or [])
        if isinstance(report, SoftReportMsg):
            summary["is_satisfied"] = report.is_satisfied
            summary["violations"] = len(getattr(report, "violations", []) or [])
        if isinstance(report, ConsReportMsg):
            summary["severity_level"] = report.severity_level
            summary["inconsistencies"] = len(getattr(report, "inconsistencies", []) or [])
        return summary

    def _build_hard_error_report(self, trace_id: str, producer: str, error: Exception) -> HardReportMsg:
        """Fallback HardReportMsg when the hard agent fails."""
        return HardReportMsg(
            trace_id=trace_id,
            producer=producer,
            round=2,
            violations=[{
                "type": "error",
                "description": f"Hard constraint evaluation error: {error}",
            }],
            is_feasible=False,
            severity_scores={},
        )

    def _build_soft_error_report(self, trace_id: str, producer: str, error: Exception) -> SoftReportMsg:
        """Fallback SoftReportMsg when the soft agent fails."""
        return SoftReportMsg(
            trace_id=trace_id,
            producer=producer,
            round=2,
            is_satisfied=False,
            violations=[{"type": "error", "description": f"Soft constraint evaluation error: {error}"}],
            improvement_opportunities=[{"description": f"Soft constraint evaluation error: {error}"}],
        )

    def _build_cons_error_report(self, trace_id: str, producer: str, error: Exception) -> ConsReportMsg:
        """Fallback ConsReportMsg when the consistency agent fails."""
        return ConsReportMsg(
            trace_id=trace_id,
            producer=producer,
            round=2,
            inconsistencies=[{
                "type": "error",
                "description": f"Consistency evaluation error: {error}",
            }],
            severity_level="error",
            suggestions=[],
        )
