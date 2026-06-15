"""
CILAPipeline: Blackboard-based Multi-Agent Orchestrator.

Blackboard / Message Bus パターンに基づく
マルチエージェント・オーケストレータ
"""

import time
import uuid
from typing import Any, Dict, List, Optional
from datetime import datetime
from dataclasses import dataclass, field

from ..blackboard import (
    Blackboard,
    PipelineResultMsg,
    ProposalSummary,
    TraceLog,
)
from ..understanding import (
    UserRequestAgent,
    ContextCollectorAgent,
    CommandParserAgent,
    IntentExtractorAgent,
    UnderstandingAggregator,
)
from ..constraint_reasoning import (
    ConstraintReasoningAgent,
    ConstraintAdjudicator,
)
from ..optimization import (
    AdjustmentRequestAgent,
    RecommendationAgent,
    HeuristicRecommendationAgent,
    RecursiveOptimizationAgent,
    PlanSelector,
    BestProposalSelector,
)
from ...config.loader import get_optimization_config


@dataclass
class PipelineResult:
    """パイプライン実行結果を格納するデータクラス"""

    request_id: str
    trace_id: str
    success: bool
    final_command: Optional[Dict[str, Any]] = None
    rejected: bool = False
    rejection_reason: Optional[str] = None
    constraint_report: Optional[Dict[str, Any]] = None
    rationale: Optional[str] = None
    proposals: List[Dict[str, Any]] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    trace_log: Optional[Dict[str, Any]] = None
    trace_entries: List[Dict[str, Any]] = field(default_factory=list)
    layer_timings: Dict[str, float] = field(default_factory=dict)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    execution_time_ms: float = 0.0
    history: List["PipelineResult"] = field(default_factory=list, repr=False)
    
    # 中間結果の詳細
    user_command: Optional[str] = None
    normalized_request: Optional[Dict[str, Any]] = None
    parsed_commands: Optional[Dict[str, Any]] = None
    intent: Optional[Dict[str, Any]] = None
    adjustment_spec: Optional[Dict[str, Any]] = None
    original_user_request: Optional[str] = None  # ACCEPT時のユーザ要求（最終出力）

    def to_dict(self) -> Dict[str, Any]:
        """結果を辞書に変換。"""
        return {
            "request_id": self.request_id,
            "trace_id": self.trace_id,
            "success": self.success,
            "final_command": self.final_command,
            "rejected": self.rejected,
            "rejection_reason": self.rejection_reason,
            "constraint_report": self.constraint_report,
            "rationale": self.rationale,
            "proposals": self.proposals,
            "errors": self.errors,
            "layer_timings": self.layer_timings,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "execution_time_ms": self.execution_time_ms,
            "trace_log": self.trace_log,
            "trace_entries": self.trace_entries,
            "user_command": self.user_command,
            "normalized_request": self.normalized_request,
            "parsed_commands": self.parsed_commands,
            "intent": self.intent,
            "adjustment_spec": self.adjustment_spec,
            "original_user_request": self.original_user_request,
        }
    
    def display_execution_summary(self, verbose: bool = True) -> str:
        """実行結果の詳細サマリーを表示用にフォーマット（簡潔版）。
        
        Args:
            verbose: 使用されていない（互換性のため残存）
        
        Returns:
            フォーマットされたサマリー文字列
        """
        lines = []
        lines.append("\n" + "="*80)
        lines.append("Pipeline Execution Report")
        lines.append("="*80)
        
        # ユーザリクエスト
        if self.user_command:
            lines.append(f"\n[User Request]\n  {self.user_command}")
        
        # ユーザ意図（LLM推論）
        if self.intent:
            lines.append(f"\n[User Intent (LLM Extracted)]")
            lines.append(f"  Primary Goal: {self.intent.get('primary_goal', 'N/A')}")
            priorities = self.intent.get('priorities', {})
            if priorities:
                prio_str = ", ".join([f"{k}={v:.1f}" for k, v in priorities.items()])
                lines.append(f"  Priorities: {prio_str}")
        
        # 解析されたコマンド
        if self.parsed_commands:
            commands = self.parsed_commands.get('commands', [])
            if commands:
                cmd = commands[0]
                lines.append(f"\n[Parsed Command Analysis]")
                lines.append(f"  Device: {cmd.get('device', 'N/A'):15} Action: {cmd.get('action', 'N/A')}")
        
        # 制約評価結果
        if self.constraint_report:
            lines.append(f"\n[Constraint Evaluation Results]")
            
            hard = self.constraint_report.get('hard_report', {})
            hard_status = "✓ PASS" if hard.get('is_feasible', False) else "✗ FAIL"
            hard_violations = len(hard.get('violations', []))
            lines.append(f"  Hard Constraints:        {hard_status:8} ({hard_violations} violations)")
            if hard_violations > 0 and hard.get('violations'):
                for v in hard.get('violations', []):
                    lines.append(f"    - {v.get('rule', 'N/A')}")
            
            soft = self.constraint_report.get('soft_report', {})
            soft_status = "✓ PASS" if soft.get('is_satisfied', True) else "✗ FAIL"
            soft_violations = len(soft.get('violations', []))
            lines.append(f"  Soft Constraints:        {soft_status:8} ({soft_violations} violations)")
            
            cons = self.constraint_report.get('cons_report', {})
            cons_status = "✓ PASS" if cons.get('severity_level') in ['none', 'minor'] else "✗ FAIL"
            cons_level = cons.get('severity_level', 'unknown')
            lines.append(f"  Consistency Constraints: {cons_status:8} (Level: {cons_level})")
        
        # 調整要求（制約違反時）
        if self.adjustment_spec:
            goals = self.adjustment_spec.get('adjustment_goals', {})
            if goals or self.adjustment_spec.get('violations_to_resolve'):
                lines.append(f"\n[Adjustment Request]")
                # 違反の詳細
                violations = self.adjustment_spec.get('violations_to_resolve', [])
                if violations:
                    lines.append(f"  Violations to Resolve: {len(violations)}")
                    for v in violations:
                        if isinstance(v, dict):
                            desc = v.get('description', v.get('rule', 'Unknown'))
                            lines.append(f"    - {desc}")
                        else:
                            lines.append(f"    - {str(v)}")
                
                # LLM提案
                if goals.get('llm_suggestion'):
                    suggestion = goals.get('llm_suggestion')
                    lines.append(f"\n  LLM Generated Solution:")
                    # 改行で分割して表示
                    suggestion_lines = suggestion.split('\n')
                    for line in suggestion_lines:
                        if line.strip():
                            lines.append(f"    {line.strip()}")
                
                # 調整要求
                adjustment_proposals = goals.get('adjustment_proposals', goals.get('alternatives', []))
                if adjustment_proposals:
                    lines.append(f"\n  Adjustment Proposals: {len(adjustment_proposals)} available")
                    for i, prop in enumerate(adjustment_proposals, 1):
                        if isinstance(prop, dict):
                            prop_desc = prop.get('command', prop.get('suggestion', 'N/A'))
                            lines.append(f"    {i}. {str(prop_desc)}")
                        else:
                            lines.append(f"    {i}. {str(prop)}")
        
        # 最終判定
        lines.append(f"\n[Final Decision]")
        if self.final_command:
            # ACCEPT: 制約を満たしており、元のコマンドを実行
            lines.append(f"  Status: ✅ ACCEPTED")
            
            # 最終要求：元のユーザ要求を表示
            if self.original_user_request:
                lines.append(f"\n  [Final Request]")
                lines.append(f"  {self.original_user_request}")
            
            commands = self.final_command.get('commands', [])
            lines.append(f"\n  Commands to Execute: {len(commands)}")
            for i, cmd in enumerate(commands, 1):
                device = cmd.get('device', 'Unknown')
                action = cmd.get('action', 'Unknown')
                params = cmd.get('parameters', {})
                lines.append(f"    {i}. {device} → {action} {params}")
        else:
            # ADJUST または REJECT: 制約違反があり、調整提案または拒否
            if self.rejected:
                # REJECT: Hard制約違反など、実行不可
                lines.append(f"  Status: ❌ REJECTED")
            else:
                # ADJUST: Soft/整合性制約違反、調整案を提示
                lines.append(f"  Status: ⚠️  ADJUSTED")
            
            if self.rejection_reason:
                lines.append(f"  Reason: {self.rejection_reason}")
            
            # 最終要求：調整要求または代替要求を表示
            if self.adjustment_spec and 'final_recommendation' in self.adjustment_spec:
                final_rec = self.adjustment_spec['final_recommendation']
                details = final_rec.get('details', {}) or {}
                lines.append(f"\n  [Final Request]")

                reasoning = final_rec.get('reasoning') or ''
                if reasoning:
                    for line in reasoning.split('\n'):
                        if line.strip():
                            lines.append(f"    Reason: {line.strip()}")

                details_type = details.get('type')

                if details_type == 'hard_alternative':
                    alt = details.get('alternative', {})
                    lines.append(f"    Alternative:")
                    lines.append(f"      Title: {alt.get('title', '代替案')}")
                    lines.append(f"      説明: {alt.get('description', '')}")
                    lines.append(f"      提案理由: {alt.get('why_this_works', '')}")
                elif details_type == 'soft_adjustment':
                    adj = details.get('adjustment', {})
                    lines.append(f"    Adjustment:")
                    lines.append(f"      タイトル: {adj.get('title', '調整案')}")
                    lines.append(f"      説明: {adj.get('description', '')}")
                    lines.append(f"      効果: {adj.get('why_effective', '')}")
                elif details_type == 'consistency_resolution':
                    res = details.get('resolution', {})
                    lines.append(f"    Resolution:")
                    lines.append(f"      タイトル: {res.get('title', '解決案')}")
                    lines.append(f"      説明: {res.get('description', '')}")
                    lines.append(f"      解決理由: {res.get('why_this_resolves', '')}")
                elif details_type in ['hard_with_soft', 'hard_with_cons', 'all_combined']:
                    combined = details.get('combined', {})
                    if 'hard_alternative' in combined:
                        alt = combined['hard_alternative']
                        lines.append(f"    Hard Alternative: {alt.get('description', '')}")
                    if 'cons_resolution' in combined:
                        res = combined['cons_resolution']
                        lines.append(f"    Consistency Resolution: {res.get('description', '')}")
                    if 'soft_adjustment' in combined:
                        adj = combined['soft_adjustment']
                        lines.append(f"    Soft Adjustment: {adj.get('description', '')}")
                else:
                    suggestion = final_rec.get('suggestion', '')
                    if suggestion:
                        suggestion_lines = suggestion.split('\n')
                        for line in suggestion_lines:
                            if line.strip():
                                lines.append(f"    Suggestion: {line.strip()}")
                    else:
                        lines.append(f"    (No suggestion available)")

                # commandsが空でない場合のみ表示
                commands = final_rec.get('commands', [])
                if commands:
                    lines.append(f"\n    Structured Commands:")
                    for i, cmd in enumerate(commands, 1):
                        device = cmd.get('device', 'Unknown')
                        action = cmd.get('action', 'Unknown')
                        params = cmd.get('parameters', {})
                        lines.append(f"      {i}. {device} → {action} {params}")
            else:
                # デバッグ情報
                if self.adjustment_spec:
                    lines.append(f"\n  (adjustment_spec exists but no final_recommendation)")
        
        lines.append("\n" + "="*80)
        
        return "\n".join(lines)


class CILAPipeline:
    """
    Blackboard-based Multi-Agent Orchestrator.

    実行フロー：
    1. Round 1 (Understanding): 要求理解
    2. Round 2 (Constraint Reasoning): 制約推論
    3. Round 3 (Adjustment): 調整・最適化（必要に応じて）
    4. Finalize: 結果生成
    """

    def __init__(
        self,
        use_llm_command_parsing: bool = True,
        multi_device_mode: str = "first_only",
        constraint_config: Optional[Any] = None,
    ):
        """
        パイプラインの初期化。
        
        Args:
            use_llm_command_parsing: LLMを使用したコマンド解析の有効化（意図抽出は常にLLM）
            multi_device_mode: 複数デバイス処理モード
                - "first_only": 最初のデバイスのみ処理（デフォルト）
                - "sequential": 複数デバイスを逐次的に処理（Option 1）
                - "parallel": 複数デバイスを並列評価+相互作用チェック（Option 2）
            constraint_config: 制約評価設定（比較実験用）
        """
        self.request_counter = 0
        self.history: List[PipelineResult] = []
        self.use_llm_command_parsing = use_llm_command_parsing
        self.multi_device_mode = multi_device_mode
        self.constraint_config = constraint_config  # 制約評価設定を保存

        # 設定読み込み
        cfg = get_optimization_config()

        # エージェントの初期化
        self.user_request_agent = UserRequestAgent()
        self.context_collector_agent = ContextCollectorAgent()
        self.command_parser_agent = CommandParserAgent(use_llm=use_llm_command_parsing)
        self.intent_extractor_agent = IntentExtractorAgent()  # 常にLLMを使用
        self.understanding_aggregator = UnderstandingAggregator()

        self.constraint_reasoning_agent = ConstraintReasoningAgent(multi_device_mode=multi_device_mode)
        self.constraint_adjudicator = ConstraintAdjudicator()

        self.adjustment_request_agent = AdjustmentRequestAgent()
        # フェーズA: 複数の推薦エージェント（競争的生成）
        self.recommendation_agents: List[Any] = [
            RecommendationAgent(),
            HeuristicRecommendationAgent(),
        ]
        self.recursive_optimization_agent = RecursiveOptimizationAgent(
            max_iterations=cfg['optimization']['max_iterations']
        )
        rk = cfg['ranker']
        self.plan_selector = PlanSelector(
            hard_feasible_weight=rk['hard_feasible_weight'],
            soft_score_weight=rk['soft_score_weight'],
            consistency_penalty=rk['consistency_penalty'],
            min_accept_score=rk['min_accept_score'],
        )

    # ========================================================================
    # メインエントリポイント
    # ========================================================================

    def execute(
        self,
        user_command: str,
        env: Optional[Dict[str, Any]] = None,
        **kwargs,
    ) -> PipelineResult:
        """
        パイプラインを実行。

        Args:
            user_command: ユーザーのリクエスト
            env: 環境情報（デバイス、状態、権限など）
            **kwargs: その他のオプション

        Returns:
            PipelineResult
        """
        start_time = time.time()
        start_datetime = datetime.now()

        # リクエストID とトレースID の生成
        self.request_counter += 1
        request_id = str(self.request_counter)
        trace_id = str(uuid.uuid4())

        # Blackboard の初期化
        blackboard = Blackboard(trace_id)

        # 結果オブジェクトの初期化
        result = PipelineResult(
            request_id=request_id,
            trace_id=trace_id,
            success=False,
            started_at=start_datetime,
            user_command=user_command,  # ユーザコマンドを保存
        )

        try:
            # シナリオ固有のルールをロード
            scenario_dir = kwargs.get("scenario_dir")
            if scenario_dir:
                self.load_scenario_constraint_rules(scenario_dir)
            
            # 入力バリデーション
            if not isinstance(user_command, str) or not user_command.strip():
                result.rejected = True
                result.rejection_reason = "Empty user command"
                result.success = True
                return self._finalize_result(result, Blackboard(trace_id))
            # ========================================================================
            # Round 1: Understanding
            # ========================================================================
            print("\n[Pipeline] Round 1: Understanding starting...")
            round1_start = time.time()

            # UserRequestAgent
            normalized_req_msg = self.user_request_agent.process(blackboard, trace_id, user_command)

            # ContextCollectorAgent
            context_msg = self.context_collector_agent.process(blackboard, trace_id, env, kwargs.get("states"))

            # CommandParserAgent
            parsed_cmd_msg = self.command_parser_agent.process(
                blackboard, trace_id, user_command
            )

            # IntentExtractorAgent
            intent_msg = self.intent_extractor_agent.process(blackboard, trace_id)

            # UnderstandingAggregator
            task_spec_msg = self.understanding_aggregator.process(blackboard, trace_id)

            if not task_spec_msg.readiness_to_evaluate:
                raise ValueError("Round 1: Task spec not ready for evaluation")

            round1_time = (time.time() - round1_start) * 1000
            result.layer_timings["round1_understanding"] = round1_time

            print("[Pipeline] Round 1 completed. TaskSpec ready for Round 2.")

            # ========================================================================
            # Round 2: Constraint Reasoning
            # ========================================================================
            print(f"\n[Pipeline] Round 2: Constraint Reasoning starting...")
            round2_start = time.time()

            # ConstraintReasoningAgent
            hard_report, soft_report, cons_report = self.constraint_reasoning_agent.evaluate(
                blackboard, trace_id, task_spec_msg
            )

            # ConstraintAdjudicator
            decision_msg, constraint_report_msg = self.constraint_adjudicator.adjudicate(
                blackboard, trace_id, hard_report, soft_report, cons_report
            )

            round2_time = (time.time() - round2_start) * 1000
            result.layer_timings["round2_constraint_reasoning"] = round2_time
            
            print(f"[Pipeline] Decision: {decision_msg.decision}")

            # 判断結果に基づく分岐
            # - ACCEPT: 制約満足、元のコマンドを採用、Round 3 スキップ
            # - REJECT: ハード制約違反、調整案は生成し評価するが最終的には NOT ACCEPTED
            # - ADJUST: ソフト/整合性制約違反、Round 3 で調整案を生成
            
            result.constraint_report = constraint_report_msg.model_dump(mode='json')

            # 全ての制約が満たされている場合のみ調整要求を生成しない。
            # REJECT でも ADJUST でも、意図を保持した調整仕様を必ず生成する。
            adjust_spec_msg = None
            adjust_spec_time = 0
            if decision_msg.decision != "ACCEPT":
                print("\n[Pipeline] Generating adjustment request (constraint violations detected)...")
                adjust_spec_start = time.time()
                try:
                    adjust_spec_msg = self.adjustment_request_agent.process(
                        blackboard, trace_id, constraint_report_msg
                    )
                    result.adjustment_spec = {
                        'violations_to_resolve': adjust_spec_msg.violations_to_resolve,
                        'adjustment_goals': getattr(adjust_spec_msg, 'adjustment_goals', {}),
                    }
                except Exception as e:
                    print(f"[Pipeline] Adjustment spec generation failed: {e}")
                    result.adjustment_spec = None

                adjust_spec_time = (time.time() - adjust_spec_start) * 1000

            # ========================================================================
            # Round 3: Adjustment / Optimization（ADJUST と REJECT の場合）
            # ========================================================================
            if decision_msg.decision in ["ADJUST", "REJECT"]:
                print("\n[Pipeline] Round 3: Adjustment/Optimization starting...")
                round3_start = time.time()
                # AdjustmentRequestAgent（既に生成済み。未生成ならフォールバックで再生成）
                if adjust_spec_msg is None:
                    adjust_spec_msg = self.adjustment_request_agent.process(
                        blackboard, trace_id, constraint_report_msg
                    )

                # 複数の推奨エージェントから候補を収集
                candidates: List[Any] = []
                for rec in self.recommendation_agents:
                    try:
                        cands = rec.process(blackboard, trace_id, adjust_spec_msg)
                        if cands:
                            candidates.extend(cands)
                    except Exception as e:
                        result.errors.append(f"Recommendation error from {getattr(rec, 'name', type(rec).__name__)}: {str(e)}")

                # RecursiveOptimizationAgent
                iterations = self.recursive_optimization_agent.optimize(
                    blackboard, trace_id, candidates, self.constraint_reasoning_agent, task_spec_msg
                )

                # ========================================================================
                # 最終提案の選択：decision_type に応じて異なるロジックを適用
                # ========================================================================
                decision_type = decision_msg.decision  # "ADJUST" or "REJECT"
                
                # デバッグ情報
                print(f"[Pipeline] Round 3 Selection Logic:")
                print(f"  Iterations count: {len(iterations)}")
                print(f"  Candidates count: {len(candidates)}")
                print(f"  Decision type: {decision_type}")

                selected_candidate = None
                selection_reason = ""

                # まず LLM ベース選択（PlanSelector）を試行。失敗時は既存ロジックへフォールバック。
                try:
                    if candidates:
                        final_cmd_msg, rationale_msg = self.plan_selector.select(
                            blackboard=blackboard,
                            trace_id=trace_id,
                            candidates=candidates,
                            iterations=iterations,
                        )
                        selected_candidate = next(
                            (c for c in candidates if c.plan_id == final_cmd_msg.plan_id),
                            None,
                        )
                        selection_reason = rationale_msg.full_explanation or final_cmd_msg.selection_rationale
                except Exception as e:
                    result.errors.append(f"PlanSelector error: {str(e)}")

                if selected_candidate is None:
                    # フォールバック: 既存の制約満足度ベース選択
                    selected_candidate, selection_reason = BestProposalSelector.select_best_proposal(
                        iterations=iterations,
                        candidates=candidates,
                        decision_type=decision_type,
                        original_commands=parsed_cmd_msg.commands,  # REJECT 時に異なる案を優先
                    )
                
                print(f"  Selected candidate: {selected_candidate is not None}")
                print(f"  Selection reason: {selection_reason}")

                # 調整要求は自然言語のみとし、実行コマンドを生成しない
                # ADJUST の場合は拒否ではなく調整済みとして扱う
                if decision_type == "ADJUST":
                    result.rejected = False
                else:
                    result.rejected = True
                result.final_command = None

                # 最終調整要求（テキスト提案）を格納
                result.adjustment_spec = result.adjustment_spec or {}
                
                # 新しいResolverから詳細な調整提案を取得
                suggestion_text = None
                adjustment_details = None
                reasoning_text = None
                
                # adjust_spec_msgから詳細な調整情報を取得
                if adjust_spec_msg and hasattr(adjust_spec_msg, 'adjustment_goals'):
                    adjustment_goals = adjust_spec_msg.adjustment_goals
                    final_adjustment = adjustment_goals.get('final_adjustment', {})
                    
                    if final_adjustment:
                        adjustment_type = final_adjustment.get('type', 'unknown')
                        
                        # Hard制約による代替案
                        if adjustment_type == 'hard_only' and 'hard_alternative' in final_adjustment:
                            hard_alt = final_adjustment['hard_alternative']
                            reasoning_text = final_adjustment.get('reasoning', '')
                            suggestion_text = (
                                f"【代替案】\n"
                                f"タイトル: {hard_alt.get('title', '代替案')}\n"
                                f"説明: {hard_alt.get('description', '')}\n"
                                f"提案理由: {hard_alt.get('why_this_works', '')}"
                            )
                            adjustment_details = {
                                'type': 'hard_alternative',
                                'rejection_reason': final_adjustment.get('rejection_reason', ''),
                                'alternative': hard_alt
                            }
                        
                        # Soft制約による調整
                        elif adjustment_type == 'soft_only' and 'soft_adjustment' in final_adjustment:
                            soft_adj = final_adjustment['soft_adjustment']
                            reasoning_text = final_adjustment.get('reasoning', '')
                            suggestion_text = (
                                f"【調整案】\n"
                                f"タイトル: {soft_adj.get('title', '調整案')}\n"
                                f"説明: {soft_adj.get('description', '')}\n"
                                f"効果: {soft_adj.get('why_effective', '')}"
                            )
                            adjustment_details = {
                                'type': 'soft_adjustment',
                                'adjustment': soft_adj
                            }
                        
                        # 整合性制約による解決
                        elif adjustment_type == 'cons_only' and 'cons_resolution' in final_adjustment:
                            cons_res = final_adjustment['cons_resolution']
                            reasoning_text = final_adjustment.get('reasoning', '')
                            suggestion_text = (
                                f"【解決案】\n"
                                f"タイトル: {cons_res.get('title', '解決案')}\n"
                                f"説明: {cons_res.get('description', '')}\n"
                                f"解決理由: {cons_res.get('why_this_resolves', '')}"
                            )
                            adjustment_details = {
                                'type': 'consistency_resolution',
                                'resolution': cons_res
                            }
                        
                        # 複合的な調整
                        elif adjustment_type in ['hard_with_soft', 'hard_with_cons', 'all_combined']:
                            reasoning_text = final_adjustment.get('reasoning', '')
                            parts = []
                            if 'hard_alternative' in final_adjustment:
                                parts.append(f"【Hard制約代替案】\n{final_adjustment['hard_alternative'].get('description', '')}")
                            if 'cons_resolution' in final_adjustment:
                                parts.append(f"【整合性解決】\n{final_adjustment['cons_resolution'].get('description', '')}")
                            if 'soft_adjustment' in final_adjustment:
                                parts.append(f"【Soft制約調整】\n{final_adjustment['soft_adjustment'].get('description', '')}")
                            
                            suggestion_text = "\n\n".join(parts)
                            adjustment_details = {
                                'type': adjustment_type,
                                'combined': final_adjustment
                            }
                
                # Resolverからの提案がない場合は従来の候補案を使用
                if suggestion_text is None:
                    if selected_candidate is not None:
                        suggestion_text = selected_candidate.rationale
                        adjustment_details = {'type': 'candidate_proposal', 'candidate': selected_candidate}
                    else:
                        suggestion_text = selection_reason
                        adjustment_details = {'type': 'fallback', 'reason': selection_reason}

                reasoning_text = reasoning_text or selection_reason

                result.adjustment_spec['final_recommendation'] = {
                    'commands': [],  # 実行コマンドは生成しない
                    'suggestion': suggestion_text,
                    'reasoning': reasoning_text,
                    'details': adjustment_details,
                    'note': 'Natural language adjustment request only (no executable commands).'
                }

                # 理由と表示用の文言を設定
                if decision_msg.decision == "ADJUST":
                    result.rejection_reason = "Adjustment provided as natural language; no executable commands generated"
                    result.rationale = selection_reason
                else:  # REJECT
                    result.rejection_reason = decision_msg.rationale
                    result.rationale = f"Request rejected; best natural-language alternative: {selection_reason}"

                # 表示用ログ
                print(f"\n[Final Adjustment Request]")
                if decision_type == "ADJUST":
                    print(f"  Status: ✅ ADJUSTED (natural language only)")
                else:
                    print(f"  Status: ❌ REJECTED (natural language only)")
                print(f"  Suggestion: {suggestion_text}")

                round3_time = (time.time() - round3_start) * 1000
                result.layer_timings["round3_optimization"] = round3_time
                result.layer_timings["round3_adjust_spec"] = adjust_spec_time

                # 候補案の要約（どの提案者が出したかも可視化）
                result.proposals = [
                    {
                        "plan_id": c.plan_id,
                        "producer": getattr(c, "producer", "unknown"),
                        "description": c.rationale,
                        "hard_feasible": getattr(c, "estimated_hard_satisfaction", None),
                        "soft_score": getattr(c, "estimated_soft_score", None),
                        "consistency_level": getattr(c, "estimated_consistency_level", None),
                    }
                    for c in candidates
                ]
                
                # 調整要求を更新（final_recommendationを保持）
                # 既存のfinal_recommendationを保存
                final_rec_backup = result.adjustment_spec.get('final_recommendation') if result.adjustment_spec else None
                result.adjustment_spec = {
                    'violations_to_resolve': adjust_spec_msg.violations_to_resolve,
                    'adjustment_goals': getattr(adjust_spec_msg, 'adjustment_goals', {}),
                }
                # final_recommendationを復元
                if final_rec_backup:
                    result.adjustment_spec['final_recommendation'] = final_rec_backup
            else:
                # ACCEPT の場合は、元のコマンドを採用し、ユーザ要求を最終出力として表示
                result.final_command = {"commands": parsed_cmd_msg.commands}
                result.rationale = "Constraints satisfied, original command accepted"
                # ユーザ要求を保存（最終出力用）
                result.original_user_request = result.user_command

            result.constraint_report = constraint_report_msg.model_dump(mode='json')
            result.success = True

        except Exception as e:
            result.errors.append(str(e))
            result.success = False
            import traceback
            tb = traceback.format_exc()
            result.errors.append(tb)
            print(f"[Pipeline] Error occurred: {str(e)}")
            print(f"[Pipeline] Traceback:\n{tb}")

        finally:
            # ========================================================================
            # Finalize
            # ========================================================================
            result = self._finalize_result(result, blackboard)

        return result

    # ========================================================================
    # Finalize
    # ========================================================================

    def _finalize_result(self, result: PipelineResult, blackboard: Blackboard) -> PipelineResult:
        """
        結果の最終化とトレースログの集約。

        Args:
            result: PipelineResult
            blackboard: Blackboard インスタンス

        Returns:
            PipelineResult（更新済み）
        """
        # タイムスタンプ
        result.completed_at = datetime.now()
        result.execution_time_ms = (
            (result.completed_at - result.started_at).total_seconds() * 1000
            if result.started_at
            else 0.0
        )

        # トレースログ
        blackboard.finalize_trace_log()
        trace_log = blackboard.get_trace_log()
        result.trace_log = {
            "trace_id": trace_log.trace_id,
            "entries": len(trace_log.entries),
            "started_at": trace_log.started_at.isoformat(),
            "completed_at": trace_log.completed_at.isoformat() if trace_log.completed_at else None,
        }
        # エージェント実行ログを展開（テスト出力用）
        result.trace_entries = [
            {
                "producer": entry.producer,
                "round": entry.round,
                "event_type": entry.event_type,
                "details": entry.details,
                "duration_ms": entry.duration_ms,
            }
            for entry in trace_log.entries
        ]
        
        # 中間メッセージの抽出
        self._extract_intermediate_messages(result, blackboard)

        # 履歴に追加
        self.history.append(result)
        result.history = list(self.history)

        return result

    # ========================================================================
    # ユーティリティ
    # ========================================================================
    
    def _extract_intermediate_messages(self, result: PipelineResult, blackboard: Blackboard) -> None:
        """Blackboardから中間メッセージを抽出してPipelineResultに保存。
        
        Args:
            result: PipelineResult インスタンス
            blackboard: Blackboard インスタンス
        """
        # NormalizedReqMsg
        normalized_msg = blackboard.read('NormalizedReqMsg')
        if normalized_msg:
            result.normalized_request = {
                'normalized_text': getattr(normalized_msg, 'normalized_text', ''),
                'clarifications': getattr(normalized_msg, 'clarifications', {}),
            }
        
        # ParsedCmdMsg
        parsed_msg = blackboard.read('ParsedCmdMsg')
        if parsed_msg:
            result.parsed_commands = {
                'commands': getattr(parsed_msg, 'commands', []),
                'command_format': getattr(parsed_msg, 'command_format', ''),
            }
        
        # IntentMsg
        intent_msg = blackboard.read('IntentMsg')
        if intent_msg:
            result.intent = {
                'primary_goal': getattr(intent_msg, 'primary_goal', ''),
                'secondary_goals': getattr(intent_msg, 'secondary_goals', []),
                'priorities': getattr(intent_msg, 'priorities', {}),
            }
        
        # AdjustSpecMsg
        adjust_msg = blackboard.read('AdjustSpecMsg')
        if adjust_msg:
            # 既存の final_recommendation を保持
            final_rec_backup = result.adjustment_spec.get('final_recommendation') if result.adjustment_spec else None
            result.adjustment_spec = {
                'violations_to_resolve': getattr(adjust_msg, 'violations_to_resolve', []),
                'adjustment_goals': getattr(adjust_msg, 'adjustment_goals', {}),
                'constraints_to_satisfy': getattr(adjust_msg, 'constraints_to_satisfy', {}),
            }
            # final_recommendation を復元
            if final_rec_backup:
                result.adjustment_spec['final_recommendation'] = final_rec_backup

    def load_scenario_constraint_rules(self, scenario_dir: str) -> None:
        """Load constraint rules from scenario directory and set them to agents.
        
        Args:
            scenario_dir: Path to scenario directory containing rules files
        """
        import yaml
        from pathlib import Path
        
        scenario_path = Path(scenario_dir)
        
        # Load hard rules (critical_rules.yaml)
        critical_rules_path = scenario_path / "critical_rules.yaml"
        if critical_rules_path.exists():
            with open(critical_rules_path, 'r', encoding='utf-8') as f:
                hard_rules = yaml.safe_load(f)
                if isinstance(hard_rules, list):
                    self.constraint_reasoning_agent.hard_agent.set_hard_rules(hard_rules)
        
        # Load soft rules (flexible_rules.yaml)
        flexible_rules_path = scenario_path / "flexible_rules.yaml"
        if flexible_rules_path.exists():
            with open(flexible_rules_path, 'r', encoding='utf-8') as f:
                soft_rules = yaml.safe_load(f)
                if isinstance(soft_rules, list):
                    self.constraint_reasoning_agent.soft_agent.set_soft_rules(soft_rules)

        # Load scenario-specific device schema for Round1 command parsing
        devices_path = scenario_path / "devices.yaml"
        if devices_path.exists():
            loaded = self.command_parser_agent.load_device_definitions_from_file(str(devices_path))
            if not loaded:
                print(f"[Pipeline] WARNING: Failed to load scenario devices from {devices_path}")

    def get_history(self) -> List[PipelineResult]:
        """実行履歴を取得。"""
        return list(self.history)

    def clear_history(self) -> None:
        """履歴をクリア。"""
        self.history.clear()

    def get_stats(self) -> Dict[str, Any]:
        """統計情報を取得。"""
        return {
            "total_executions": len(self.history),
            "successful": sum(1 for r in self.history if r.success),
            "rejected": sum(1 for r in self.history if r.rejected),
            "with_errors": sum(1 for r in self.history if r.errors),
        }

# ========================================================================
# Helper Functions（パイプライン用ヘルパー関数）
# ========================================================================

def _find_best_alternative_for_rejection(iterations: List, original_commands: List[Dict[str, Any]]) -> Optional[Any]:
    """
    REJECT/ADJUST 失敗時に、最適な代替提案を探す。
    
    優先順：
    1. 元のコマンドと異なり、最も制約を満たすもの
    2. ない場合は、最も制約を満たすもの全般
    """
    if not iterations:
        return None
    
    # 各候補ごとに最良の反復を抽出
    best_by_plan = {}
    for iteration in iterations:
        plan_id = iteration.candidate_plan.plan_id
        
        if plan_id not in best_by_plan:
            best_by_plan[plan_id] = iteration
        else:
            existing = best_by_plan[plan_id]
            # 制約満足度でソート
            if _is_better_iteration(iteration, existing):
                best_by_plan[plan_id] = iteration
    
    if not best_by_plan:
        return None
    
    # 元のコマンドと異なる案を優先
    best_different = None
    for iteration in best_by_plan.values():
        if not _commands_equal(iteration.candidate_plan.commands, original_commands):
            if best_different is None or _is_better_iteration(iteration, best_different):
                best_different = iteration
    
    if best_different:
        return best_different.candidate_plan
    
    # 異なる案がない場合は最良案
    return max(best_by_plan.values(), key=lambda x: _get_constraint_satisfaction_score(x)).candidate_plan


def _is_better_iteration(iter1: Any, iter2: Any) -> bool:
    """2つの反復結果を比較。iter1 がより良い場合 True。"""
    eval1 = iter1.re_evaluation_result
    eval2 = iter2.re_evaluation_result
    
    hard1 = eval1.hard_report.is_feasible if hasattr(eval1, 'hard_report') else False
    hard2 = eval2.hard_report.is_feasible if hasattr(eval2, 'hard_report') else False
    
    if hard1 != hard2:
        return hard1
    
    soft1 = eval1.soft_report.is_satisfied if hasattr(eval1, 'soft_report') else True
    soft2 = eval2.soft_report.is_satisfied if hasattr(eval2, 'soft_report') else True
    
    if soft1 != soft2:
        return soft1
    
    cons1 = eval1.cons_report.severity_level if hasattr(eval1, 'cons_report') else 'unknown'
    cons2 = eval2.cons_report.severity_level if hasattr(eval2, 'cons_report') else 'unknown'
    
    level_priority = {'none': 0, 'minor': 1, 'moderate': 2, 'severe': 3, 'unknown': 4}
    return level_priority.get(cons1, 4) < level_priority.get(cons2, 4)


def _get_constraint_satisfaction_score(iteration: Any) -> float:
    """反復結果の制約満足度スコアを計算。"""
    eval_result = iteration.re_evaluation_result
    
    score = 0.0
    
    # ハード制約（最も重要）
    if hasattr(eval_result, 'hard_report'):
        score += 1000 if eval_result.hard_report.is_feasible else 0
    
    # ソフト制約
    if hasattr(eval_result, 'soft_report'):
        score += 100 if eval_result.soft_report.is_satisfied else 0
    
    # 整合性制約
    if hasattr(eval_result, 'cons_report'):
        level = eval_result.cons_report.severity_level
        level_score = {'none': 10, 'minor': 5, 'moderate': 2, 'severe': 0, 'unknown': 0}
        score += level_score.get(level, 0)
    
    return score


def _commands_equal(cmd1: List[Dict[str, Any]], cmd2: List[Dict[str, Any]]) -> bool:
    """2つのコマンドリストが等しいかを判定。"""
    if not cmd1 or not cmd2:
        return cmd1 == cmd2
    
    if len(cmd1) != len(cmd2):
        return False
    
    for c1, c2 in zip(cmd1, cmd2):
        if c1.get('device') != c2.get('device') or c1.get('action') != c2.get('action'):
            return False
    
    return True
