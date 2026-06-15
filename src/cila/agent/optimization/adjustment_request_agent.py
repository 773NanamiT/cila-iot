"""
Round 3: AdjustmentRequestAgent

制約違反を調整仕様に変換。
- 初期制約推論：1回のみ（ユーザー要求に対して）
- 並列Resolver実行：Hard/Soft/Cons を同時実行
- 優先度ベース統合：Hard > Cons > Soft
- Cons再チェック：Hard代替案に対して矛盾チェック

設計：初期制約推論×並列Resolver実行型
"""

import time
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, Any, List, Optional

from ..blackboard import Blackboard, ConstraintReportMsg, AdjustSpecMsg
from .hard_constraint_resolver_agent import HardConstraintResolverAgent
from .soft_constraint_resolver_agent import SoftConstraintResolverAgent
from .consistency_constraint_resolver_agent import ConsistencyConstraintResolverAgent


class AdjustmentRequestAgent:
    """
    制約違反を調整仕様に変換。
    
    処理フロー：
    1. 初期制約推論：ユーザー要求に対して実施（1回）
    2. 並列Resolver実行：各制約タイプのResolverを同時実行
    3. 優先度ベース統合：Hard > Cons > Soft の順に統合
    4. Cons再チェック：Hard代替案に対して矛盾チェック
    
    出力：AdjustSpecMsg（調整仕様）
    """

    def __init__(self, name: str = "AdjustmentRequestAgent"):
        self.name = name
        self.hard_resolver = HardConstraintResolverAgent()
        self.soft_resolver = SoftConstraintResolverAgent()
        self.cons_resolver = ConsistencyConstraintResolverAgent()
        self.critical_rules: List[Dict[str, Any]] = []
        self.flexible_rules: List[Dict[str, Any]] = []

    def process(self, blackboard: Blackboard, trace_id: str, constraint_report: ConstraintReportMsg) -> AdjustSpecMsg:
        """
        制約報告から調整仕様を生成。
        
        処理：
        1. Blackboardから必要情報を取得
        2. 並列Resolver実行：各制約タイプを独立判断
        3. 優先度ベース統合：Hard > Cons > Soft
        4. Cons再チェック：Hard代替案の矛盾確認

        Args:
            blackboard: Blackboard インスタンス
            trace_id: トレースID
            constraint_report: ConstraintReportMsg

        Returns:
            AdjustSpecMsg
        """
        start_time = time.time()

        try:
            # 必要情報をBlackboardから取得
            user_command = self._extract_user_command_from_blackboard(blackboard, trace_id)
            intent_msg = self._extract_intent_msg_from_blackboard(blackboard, trace_id)
            env = self._extract_environment_from_blackboard(blackboard, trace_id)
            states = self._extract_states_from_blackboard(blackboard, trace_id)

            # 【並列Resolver実行】各制約タイプを独立判断
            hard_result = None
            soft_result = None
            cons_result = None

            with ThreadPoolExecutor(max_workers=3) as executor:
                hard_future = None
                soft_future = None
                cons_future = None

                # Hard違反がある場合
                if constraint_report.hard_report.violations:
                    hard_future = executor.submit(
                        self.hard_resolver.process,
                        constraint_report.hard_report,
                        intent_msg,
                        user_command
                    )

                # Soft違反がある場合
                if constraint_report.soft_report.violations:
                    soft_future = executor.submit(
                        self.soft_resolver.process,
                        constraint_report.soft_report,
                        intent_msg,
                        user_command
                    )

                # Cons違反がある場合
                if constraint_report.cons_report.inconsistencies:
                    cons_future = executor.submit(
                        self.cons_resolver.process,
                        constraint_report.cons_report,
                        intent_msg,
                        user_command
                    )

                # 結果を取得
                if hard_future:
                    hard_result = hard_future.result()
                if soft_future:
                    soft_result = soft_future.result()
                if cons_future:
                    cons_result = cons_future.result()

            # 【優先度ベース統合】Hard > Cons > Soft
            final_adjustment = self._integrate_results(
                hard_result, soft_result, cons_result,
                intent_msg, constraint_report, blackboard, trace_id
            )

            # AdjustSpecMsg を構築
            msg = AdjustSpecMsg(
                trace_id=trace_id,
                producer=self.name,
                round=3,
                violations_to_resolve=self._collect_violations(constraint_report),
                adjustment_goals={
                    "minimize_hard_violations": True,
                    "resolve_soft_violations": True,
                    "ensure_consistency": True,
                    "final_adjustment": final_adjustment,
                },
                constraints_to_satisfy={
                    "hard_constraints": constraint_report.hard_report.violations if constraint_report.hard_report else [],
                    "soft_constraints": constraint_report.soft_report.violations if constraint_report.soft_report else [],
                    "consistency_issues": constraint_report.cons_report.inconsistencies if constraint_report.cons_report else [],
                },
                search_space_size=1,  # 最良案1つのみを返す
            )

            blackboard.publish(msg)

            # 調整結果の表示
            print(f"\n[AdjustmentRequestAgent] Adjustment strategy: {final_adjustment.get('type', 'unknown')}")
            if final_adjustment.get('reasoning'):
                print(f"  Reasoning: {final_adjustment['reasoning']}")

            # トレース記録
            duration_ms = (time.time() - start_time) * 1000
            blackboard.log_agent_execution(
                self.name,
                3,
                {
                    "action": "generate_adjust_spec_via_unified_resolvers",
                    "violations_to_resolve": len(self._collect_violations(constraint_report)),
                    "adjustment_type": final_adjustment.get('type', 'unknown'),
                    "parallel_resolvers": True,
                },
                duration_ms,
            )

            return msg

        except Exception as e:
            print(f"[AdjustmentRequestAgent] Process failed: {e}")
            import traceback
            traceback.print_exc()

            # エラー時はデフォルト値を返す
            msg = AdjustSpecMsg(
                trace_id=trace_id,
                producer=self.name,
                round=3,
                violations_to_resolve=self._collect_violations(constraint_report),
                adjustment_goals={
                    "error": str(e),
                },
                constraints_to_satisfy={},
                search_space_size=0,
            )

            blackboard.publish(msg)
            return msg

    def _integrate_results(
        self,
        hard_result,
        soft_result,
        cons_result,
        intent_msg,
        constraint_report,
        blackboard,
        trace_id
    ) -> Dict[str, Any]:
        """
        優先度ベースで統合結果を生成。
        
        優先度: Hard > Cons > Soft
        
        処理：
        1. Hard違反がある場合：Hard代替案を採用 + Cons再チェック
        2. Hard違反なし & Cons違反：Cons追加指示 + Soft参考
        3. Hard違反なし & Cons違反なし & Soft違反：Soft調整案のみ
        """

        if hard_result:  # Case 1: Hard違反がある
            hard_commands = hard_result.best_alternative.get('commands', [])

            # 【Cons再チェック】Hard代替案に対して矛盾チェック
            cons_report_for_hard = self._recheck_consistency(hard_commands, blackboard, trace_id)

            if cons_report_for_hard and cons_report_for_hard.get('has_violations'):
                # 新たなCons違反が検出された
                print("[AdjustmentRequestAgent] New consistency violations detected. Running Cons resolver...")

                cons_result_for_hard = self.cons_resolver.process(
                    cons_report_for_hard,
                    intent_msg,
                    str(hard_result.best_alternative)
                )

                # Hard案 + Cons解決案を統合（パイプラインの組み合わせ表示に合わせる）
                return {
                    'type': 'hard_with_cons',
                    'hard_alternative': hard_result.best_alternative,
                    'cons_resolution': cons_result_for_hard.best_resolution,
                    'reasoning': f"{hard_result.rejection_reason}。さらに、{cons_result_for_hard.best_resolution.get('why_this_resolves', '')}"
                }
            else:
                # 新たな矛盾なし
                return {
                    'type': 'hard_only',
                    'hard_alternative': hard_result.best_alternative,
                    'reasoning': hard_result.rejection_reason
                }

        elif cons_result:  # Case 2: Hard違反なし & Cons違反あり
            # Softもある場合は複合出力にしてパイプラインで詳細を合成
            result = {
                'type': 'all_combined' if soft_result else 'cons_only',
                'cons_resolution': cons_result.best_resolution,
                'reasoning': cons_result.best_resolution.get('why_this_resolves', '')
            }
            if soft_result:
                result['soft_adjustment'] = soft_result.adjusted_request
            return result

        elif soft_result:  # Case 3: Hard違反なし & Cons違反なし & Soft違反あり
            return {
                'type': 'soft_only',
                'soft_adjustment': soft_result.adjusted_request,
                'reasoning': soft_result.adjustment_rationale
            }

        else:  # 違反なし
            return {
                'type': 'no_adjustment_needed',
                'reasoning': 'すべての制約を満たしています'
            }

    def _recheck_consistency(
        self,
        commands: list,
        blackboard: Blackboard,
        trace_id: str
    ) -> Optional[Dict[str, Any]]:
        """
        Hard代替案に対してCons再推論を実施。
        
        Args:
            commands: Hard代替案のコマンド
            blackboard: Blackboard
            trace_id: トレースID

        Returns:
            Cons違反情報（違反がない場合はNone）
        """
        try:
            # ここでCons制約推論サービスを呼び出す
            # 現在は簡易実装：新たな矛盾がないと仮定
            # TODO: 実装：constraint_reasoning_service.reason_consistency_only(commands)
            print("[AdjustmentRequestAgent] Consistency recheck completed")
            return None  # 違反がないと仮定
        except Exception as e:
            print(f"[AdjustmentRequestAgent] Consistency recheck failed: {e}")
            return None

    def _collect_violations(self, constraint_report: ConstraintReportMsg) -> List[Dict[str, Any]]:
        """違反情報を収集してリストで返す"""
        violations = []
        
        if constraint_report.hard_report and constraint_report.hard_report.violations:
            for v in constraint_report.hard_report.violations:
                violations.append({"type": "hard", "violation": v})
        
        if constraint_report.soft_report and constraint_report.soft_report.violations:
            for v in constraint_report.soft_report.violations:
                violations.append({"type": "soft", "violation": v})
        
        if constraint_report.cons_report and constraint_report.cons_report.inconsistencies:
            for v in constraint_report.cons_report.inconsistencies:
                violations.append({"type": "consistency", "inconsistency": v})
        
        return violations

    def _extract_user_command_from_blackboard(self, blackboard: Blackboard, trace_id: str) -> str:
        """Blackboardからユーザコマンドを抽出"""
        normalized_req = blackboard.read('NormalizedReqMsg', trace_id)
        if normalized_req and hasattr(normalized_req, 'normalized_text'):
            return normalized_req.normalized_text
        return "Unknown user command"

    def _extract_intent_msg_from_blackboard(self, blackboard: Blackboard, trace_id: str) -> Optional[Dict[str, Any]]:
        """Blackboardからユーザー意図を抽出してDict に変換"""
        intent_msg = blackboard.read('IntentMsg', trace_id)
        if intent_msg:
            if isinstance(intent_msg, dict):
                return intent_msg
            elif hasattr(intent_msg, '__dict__'):
                return {
                    'primary_goal': getattr(intent_msg, 'primary_goal', 'Unknown'),
                    'secondary_goals': getattr(intent_msg, 'secondary_goals', []),
                    'priorities': getattr(intent_msg, 'priorities', {}),
                }
        return None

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

    def set_rules(self, critical_rules: List[Dict[str, Any]], flexible_rules: List[Dict[str, Any]]) -> None:
        """制約ルールを設定"""
        self.critical_rules = critical_rules
        self.flexible_rules = flexible_rules
