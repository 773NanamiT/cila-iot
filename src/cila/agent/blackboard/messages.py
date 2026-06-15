"""
Message types for the Blackboard / Message Bus pattern.

各メッセージは以下の特性を持つ：
- 型安全性（Pydantic）
- メタ情報（producer, timestamp, round, confidence）
- 追跡可能性（trace_id）
"""

from typing import Any, Dict, List, Optional, Union
from datetime import datetime
from pydantic import BaseModel, Field
import uuid


class BaseMessage(BaseModel):
    """すべてのメッセージの基底クラス"""
    message_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    trace_id: str  # 要求単位の追跡ID
    producer: str  # どのエージェントが生成したか
    timestamp: datetime = Field(default_factory=datetime.now)
    round: int  # 実行ラウンド（1=Understanding, 2=Constraint, 3=Adjustment, 4=Finalize）
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)  # 信頼度

    class Config:
        arbitrary_types_allowed = True


# ============================================================================
# Round 1: Understanding フェーズのメッセージ
# ============================================================================

class RequestMsg(BaseMessage):
    """ユーザーの元々のリクエスト"""
    raw_request: str
    metadata: Dict[str, Any] = Field(default_factory=dict)


class NormalizedReqMsg(BaseMessage):
    """正規化・曖昧解消されたリクエスト"""
    normalized_text: str
    clarifications: Dict[str, str] = Field(default_factory=dict)  # 曖昧解消の詳細
    detected_prohibitions: List[str] = Field(default_factory=list)  # 禁止事項の早期検知


class ContextMsg(BaseMessage):
    """環境情報（環境変数、デバイス状態、権限）"""
    device_list: Dict[str, Any]  # {device_id: device_info}
    environment_state: Dict[str, Any]  # 現在の環境状態
    device_states: Dict[str, Any] = Field(default_factory=dict)  # デバイスの状態（論理/物理）
    user_permissions: List[str]  # ユーザーが実行可能な操作
    constraints: Dict[str, Any]  # 実行環境の制約


class ParsedCmdMsg(BaseMessage):
    """コマンドをパースした中間表現"""
    commands: List[Dict[str, Any]]  # DSL/JSON/YAMLで表現された操作列
    command_format: str  # 'dsl' | 'json' | 'yaml'
    parsing_notes: Dict[str, Any] = Field(default_factory=dict)  # str | float | dict など複数の型を許可


class IntentMsg(BaseMessage):
    """ユーザーの意図・目的の抽出"""
    primary_goal: str  # メインの目的
    secondary_goals: List[str] = Field(default_factory=list)
    priorities: Dict[str, float] = Field(default_factory=dict)  # 優先度スコア
    constraints_from_intent: Dict[str, Any] = Field(default_factory=dict)


class TaskSpecMsg(BaseMessage):
    """Round 1 の集約結果：この要求を機械処理するための最終仕様"""
    normalized_request: NormalizedReqMsg
    parsed_commands: ParsedCmdMsg
    intent: IntentMsg
    context: ContextMsg
    consistency_check: Dict[str, bool] = Field(default_factory=dict)  # 整合性検査の結果
    readiness_to_evaluate: bool = True  # Round 2 へ進む準備が整ったか


# ============================================================================
# Round 2: Constraint Reasoning フェーズのメッセージ
# ============================================================================

class HardReportMsg(BaseMessage):
    """ハード制約の評価結果"""
    violations: List[Dict[str, Any]] = Field(default_factory=list)  # 違反の詳細
    is_feasible: bool  # ハード制約を満たす方法が存在するか
    severity_scores: Dict[str, float] = Field(default_factory=dict)  # 違反の深刻度


class SoftReportMsg(BaseMessage):
    """ソフト制約の評価結果（違反の有無を二値で扱う）"""
    is_satisfied: bool  # 違反なし= True, 違反あり= False
    violations: List[Dict[str, Any]] = Field(default_factory=list)
    improvement_opportunities: List[Dict[str, Any]] = Field(default_factory=list)


class ConsReportMsg(BaseMessage):
    """整合性制約の評価結果"""
    inconsistencies: List[Dict[str, Any]] = Field(default_factory=list)  # 矛盾の詳細
    severity_level: str = Field(default="none")  # 'none' | 'minor' | 'major' | 'critical'
    suggestions: List[str] = Field(default_factory=list)  # 修正提案
    diagnostics: Dict[str, Any] = Field(default_factory=dict)  # prompt/reply/parsed などの完全ログ


class DecisionMsg(BaseMessage):
    """制約評価の統合判断"""
    decision: str = Field(...)  # 'ACCEPT' | 'REJECT' | 'ADJUST'
    rationale: str  # 判断理由
    primary_reason: str  # メインの理由（Hard違反 | Soft改善余地 | Consistency問題）
    hard_satisfied: bool
    soft_satisfied: bool = True
    consistency_satisfied: bool = True


class ConstraintReportMsg(BaseMessage):
    """Round 2 の統合結果：すべての制約評価"""
    hard_report: HardReportMsg
    soft_report: SoftReportMsg
    cons_report: ConsReportMsg
    decision: DecisionMsg
    recommended_adjustments: Dict[str, Any] = Field(default_factory=dict)


# ============================================================================
# Round 3: Adjustment / Negotiation / Optimization フェーズのメッセージ
# ============================================================================

class AdjustSpecMsg(BaseMessage):
    """調整仕様：何をどう変えるか"""
    violations_to_resolve: List[Dict[str, Any]]  # 解決すべき違反
    adjustment_goals: Dict[str, Any]  # 調整目標
    constraints_to_satisfy: Dict[str, Any]  # 満たすべき制約
    search_space_size: int = 0  # 探索空間の推定サイズ


class CandidatePlanMsg(BaseMessage):
    """候補案"""
    plan_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    commands: List[Dict[str, Any]]  # 操作列
    rationale: str  # この案を生成した理由
    estimated_hard_satisfaction: bool = True
    estimated_soft_score: float = 0.5
    estimated_consistency_level: str = "unknown"  # 'unknown' | 'consistent' | 'minor_issue' | 'major_issue'
    alternatives: List[str] = Field(default_factory=list)  # 同じレベルの調整要求ID


class OptimizationIterationMsg(BaseMessage):
    """最適化の反復ステップ"""
    iteration_number: int
    candidate_plan: CandidatePlanMsg
    re_evaluation_result: ConstraintReportMsg
    improvement_delta: Dict[str, float]  # スコア改善量
    is_feasible: bool


class FinalCommandMsg(BaseMessage):
    """最終採択コマンド"""
    commands: List[Dict[str, Any]]
    plan_id: str  # 元の候補案ID
    selection_rationale: str
    confidence_in_solution: float = Field(ge=0.0, le=1.0)


class RationaleMsg(BaseMessage):
    """調整・意思決定の理由説明"""
    full_explanation: str
    key_decisions: Dict[str, str] = Field(default_factory=dict)
    trade_offs: Dict[str, str] = Field(default_factory=dict)
    alternative_considered: List[str] = Field(default_factory=list)


# ============================================================================
# Discussion / Feedback for Re-check Loop
# ============================================================================

class DiscussionEntryMsg(BaseMessage):
    """議論ログの1エントリ（理由/反例/修正指示など）"""
    category: str = Field(..., description="reason | counter_example | repair_instruction")
    content: str
    related_plan_id: Optional[str] = None
    related_iteration: Optional[int] = None
    references: List[str] = Field(default_factory=list)


class AdjustmentFeedbackMsg(BaseMessage):
    """調整のためのフィードバック（制約違反や修正提案の束）"""
    target_plan_id: str
    violated_constraints: List[str] = Field(default_factory=list)
    suggested_fixes: List[str] = Field(default_factory=list)
    rationale_refs: List[str] = Field(default_factory=list)


class ReEvaluationBundleMsg(BaseMessage):
    """再評価の結果をまとめるバンドル（Phase 2戻し用の要約）"""
    hard_report: HardReportMsg
    soft_report: SoftReportMsg
    cons_report: ConsReportMsg
    decision: Optional[DecisionMsg] = None


# ============================================================================
# Finalization フェーズ
# ============================================================================

class TraceLogEntry(BaseMessage):
    """トレースログの一エントリ"""
    event_type: str  # 'message_published', 'agent_execution', 'decision_made'
    details: Dict[str, Any]
    duration_ms: Optional[float] = None


class TraceLog(BaseModel):
    """完全なトレースログ"""
    trace_id: str
    entries: List[TraceLogEntry] = Field(default_factory=list)
    started_at: datetime
    completed_at: Optional[datetime] = None

    class Config:
        arbitrary_types_allowed = True


# ============================================================================
# Utility / Summary Messages
# ============================================================================

class ProposalSummary(BaseModel):
    """提案の要約"""
    proposal_id: str
    description: str
    hard_feasible: bool
    soft_score: float
    consistency_level: str

    class Config:
        arbitrary_types_allowed = True


class PipelineResultMsg(BaseMessage):
    """パイプライン実行結果（Finalize 後）"""
    request_id: str  # 元のリクエストID
    final_command: Optional[FinalCommandMsg]
    rejected: bool = False
    rejection_reason: Optional[str] = None
    constraint_report: Optional[ConstraintReportMsg]
    rationale: Optional[RationaleMsg]
    proposals: List[ProposalSummary] = Field(default_factory=list)
    trace_log: TraceLog
    execution_time_ms: float
    success: bool


# ============================================================================
# メッセージのユニオン型（簡単な型チェック用）
# ============================================================================

MessageUnion = Union[
    RequestMsg, NormalizedReqMsg, ContextMsg, ParsedCmdMsg, IntentMsg, TaskSpecMsg,
    HardReportMsg, SoftReportMsg, ConsReportMsg, DecisionMsg, ConstraintReportMsg,
    AdjustSpecMsg, CandidatePlanMsg, OptimizationIterationMsg, FinalCommandMsg, RationaleMsg,
    DiscussionEntryMsg, AdjustmentFeedbackMsg, ReEvaluationBundleMsg,
    TraceLogEntry, PipelineResultMsg
]
