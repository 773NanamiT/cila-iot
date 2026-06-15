"""
Round 2: ConsConstraintAgent

整合性制約の評価：矛盾・逸脱・役割衝突の検出。
外部ツール constraints.consistency の LLM ベース評価を利用。
"""

import time
import os
from typing import Dict, Any, List, Optional

from ..blackboard import (
    Blackboard,
    ConsReportMsg,
    TaskSpecMsg,
    DiscussionEntryMsg,
    AdjustmentFeedbackMsg,
)
from ...constraints.consistency.detector import detect_conflict_by_type
from ...constraints.consistency.parser import parse_conflict_type_response


class ConsConstraintAgent:
    """
    整合性制約の評価：矛盾・逸脱・役割衝突の検出。
    外部の constraints.consistency LLM ツール から評価ロジックを呼び出す。
    """

    def __init__(self, name: str = "ConsConstraintAgent"):
        self.name = name
        # 整合性ルール（Context から取得することも可能）
        self.flexible_rules: List[Dict[str, Any]] = []
        self.prompt_module: Optional[str] = os.getenv("CILA_CONS_PROMPT_MODULE")
        self._call_count = 0  # LLM呼び出しカウンタ

    def evaluate(self, blackboard: Blackboard, trace_id: str, task_spec: TaskSpecMsg) -> ConsReportMsg:
        """
        整合性制約を評価。
        外部ツール constraints.consistency.detector の LLM ベース評価を利用。

        Args:
            blackboard: Blackboard インスタンス
            trace_id: トレースID
            task_spec: TaskSpecMsg

        Returns:
            ConsReportMsg
        """
        start_time = time.time()

        inconsistencies = []
        severity_level = "none"
        suggestions = []

        try:
            # LLM ベース評価を実行
            # TaskSpec から必要な情報を抽出
            user_command = self._extract_user_command(task_spec)
            env = self._extract_environment(task_spec)
            states = self._extract_states(task_spec)

            # 直近の議論/フィードバックを環境に注入（LLMプロンプトで参照可能に）
            feedback_info = self._collect_feedback(blackboard, trace_id)
            if feedback_info:
                env = dict(env)
                env["_recent_discussion"] = feedback_info.get("discussion", [])
                env["_recent_feedback"] = feedback_info.get("feedback", [])

            # constraints.consistency の LLM 検出器を呼び出し
            self._call_count += 1
            print(f"\n[ConsConstraintAgent] Calling detect_conflict_by_type (call #{self._call_count})...")
            conflict_result = detect_conflict_by_type(
                user_command=user_command,
                env=env,
                states=states,
                flexible_rules=self.flexible_rules,
                prompt_module=self.prompt_module,
            )
            diagnostics = {
                "user_command": user_command,
                "raw_prompt": conflict_result.get("__prompt__", ""),
                "raw_reply": conflict_result.get("__raw_reply__", ""),
                "parsed_summary": {
                    "type": conflict_result.get("type"),
                    "conflict": conflict_result.get("conflict"),
                    "step5_synthesis": conflict_result.get("step5_synthesis", ""),
                },
                "parsed_full": conflict_result.get("__full__", {}),
            }
            # 簡潔版のみログ出力（__full__は内部のみ）
            summary_log = {
                "type": conflict_result.get("type"),
                "conflict": conflict_result.get("conflict"),
                "step5_synthesis": conflict_result.get("step5_synthesis", "")
            }
            print(f"[ConsConstraintAgent] Result #{self._call_count}: {summary_log}")

            # 検出結果をパース
            if isinstance(conflict_result, dict):
                if conflict_result.get("conflict"):
                    # 整合性違反あり
                    severity_level = "major"
                    conflict_type = conflict_result.get("type", "unknown")
                    step5_synthesis = conflict_result.get("step5_synthesis", "")
                    full_reasoning = conflict_result.get("__full__", {}).get("reasoning", step5_synthesis)

                    inconsistencies.append({
                        "type": conflict_type,
                        "description": step5_synthesis,  # ターミナル表示用はstep5のみ
                        "severity": severity_level,
                        "__full_reasoning__": full_reasoning,  # 詳細ログ用
                    })

                    # 提案を生成
                    suggestions = self._generate_suggestions(conflict_type)
                else:
                    # 整合性違反なし
                    severity_level = "none"
                    inconsistencies = []
                    suggestions = []
            else:
                # LLM 結果のパースに失敗した場合はデフォルト値を使用
                severity_level = "major"
                inconsistencies = [{
                    "type": "parsing_error",
                    "description": "LLM evaluation result could not be parsed",
                }]

        except Exception as e:
            # LLM 呼び出しエラーの場合
            severity_level = "error"
            inconsistencies.append({
                "type": "evaluation_error",
                "description": f"Consistency evaluation error: {str(e)}",
            })
            diagnostics = {
                "error": str(e),
                "user_command": user_command if 'user_command' in locals() else "",
            }

        # 1つでも矛盾があれば severity_level を更新、なければ "none" に統一
        if not inconsistencies:
            severity_level = "none"
        elif severity_level == "none":
            severity_level = "major"

        msg = ConsReportMsg(
            trace_id=trace_id,
            producer=self.name,
            round=2,
            inconsistencies=inconsistencies,
            severity_level=severity_level,
            suggestions=suggestions,
            diagnostics=diagnostics if 'diagnostics' in locals() else {},
        )

        blackboard.publish(msg)

        # トレース記録
        duration_ms = (time.time() - start_time) * 1000
        blackboard.log_agent_execution(
            self.name,
            2,
            {
                "severity_level": severity_level,
                "inconsistencies_found": len(inconsistencies),
                "tool": "constraints.consistency.detector (LLM-based)",
            },
            duration_ms,
        )

        return msg

    def _collect_feedback(self, blackboard: Blackboard, trace_id: str) -> dict:
        """Blackboard履歴から議論ログと調整フィードバックを抽出して簡易整形。"""
        try:
            history = blackboard.read_history(trace_id)
            discussion = []
            feedback = []
            for m in history:
                t = m.__class__.__name__
                if t == DiscussionEntryMsg.__name__:
                    # "[category] content" 形式で格納
                    discussion.append(f"[{getattr(m, 'category', '')}] {getattr(m, 'content', '')}")
                elif t == AdjustmentFeedbackMsg.__name__:
                    fixes = getattr(m, 'suggested_fixes', []) or []
                    violated = getattr(m, 'violated_constraints', []) or []
                    feedback.append(
                        {
                            "plan": getattr(m, 'target_plan_id', ''),
                            "violated": violated,
                            "suggested": fixes,
                        }
                    )
            if discussion or feedback:
                return {"discussion": discussion, "feedback": feedback}
        except Exception:
            pass
        return {}

    def _extract_user_command(self, task_spec: TaskSpecMsg) -> str:
        """TaskSpec からユーザコマンドを抽出"""
        if task_spec.normalized_request:
            return task_spec.normalized_request.normalized_text
        return "unknown command"

    def _extract_environment(self, task_spec: TaskSpecMsg) -> Dict[str, Any]:
        """TaskSpec から環境情報を抽出（ContextMsgに準拠）"""
        if task_spec.context and getattr(task_spec.context, "environment_state", None):
            return dict(task_spec.context.environment_state)
        return {}

    def _extract_states(self, task_spec: TaskSpecMsg) -> Dict[str, Any]:
        """TaskSpec から機器状態を抽出（ContextMsgに準拠）"""
        if task_spec.context and getattr(task_spec.context, "device_states", None):
            return dict(task_spec.context.device_states)
        return {}

    def _generate_suggestions(self, conflict_type: str) -> List[str]:
        """競合タイプに基づいて改善提案を生成"""
        suggestions_map = {
            "role_conflict": [
                "ユーザの役割を確認してください",
                "権限設定を見直してください",
            ],
            "temporal_conflict": [
                "実行時刻を変更してください",
                "スケジュール競合を回避してください",
            ],
            "resource_conflict": [
                "リソース割り当てを再配分してください",
                "他の操作と調整してください",
            ],
            "semantic_conflict": [
                "コマンド意図を明確にしてください",
                "ルール定義を確認してください",
            ],
        }
        return suggestions_map.get(conflict_type, [
            "LLM評価に基づいて設定を見直してください"
        ])

    def set_flexible_rules(self, rules: List[Dict[str, Any]]) -> None:
        """整合性ルール（柔軟なルール）を設定"""
        self.flexible_rules = rules

    def set_prompt_module(self, prompt_module: str) -> None:
        """カスタムプロンプトモジュールを設定"""
        self.prompt_module = prompt_module
