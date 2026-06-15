"""
型ヒント定義（TypedDict）

このモジュールは型チェッカー（mypy等）と IDE 補完のみを目的とします。
実行時のバリデーションは行いません。
標準ライブラリのみを使用しており、追加の依存関係はありません。
"""

from typing import TypedDict, Optional, Any, List


# ==================== Layer 1: UserRequest ====================

class ParsedCommand(TypedDict):
    """パース済みコマンド"""
    device: str
    action: str
    value: Optional[Any]


class UserRequestResult(TypedDict, total=False):
    """Layer 1 (UserRequestAgent) の出力"""
    user_command: str
    parsed_commands: List[ParsedCommand]
    user_intent: str
    parser_explanation: str
    context: dict
    phase: str


# ==================== Layer 2: ConstraintReasoning ====================

class ConstraintSummary(TypedDict):
    """制約評価サマリー"""
    has_hard_conflict: bool
    has_soft_conflict: bool
    has_consistency_conflict: bool
    all_constraints_satisfied: bool


class ConstraintReasoningResult(TypedDict, total=False):
    """Layer 2 (ConstraintReasoningAgent) の出力"""
    hard: dict
    soft: dict
    consistency: dict
    summary: ConstraintSummary


# ==================== Layer 3: AdjustmentRequest ====================

class OptimizationResult(TypedDict, total=False):
    """最適化結果"""
    command: str
    reason: str
    depth: int
    user_intent: Optional[str]


class AdjustmentResult(TypedDict, total=False):
    """Layer 3 (AdjustmentRequestAgent) の出力"""
    original_command: str
    recommendation: dict
    optimized_command: str
    optimization_result: OptimizationResult
    depth: int
    process_flow: list


# ==================== Pipeline ====================

class PipelineMetadata(TypedDict, total=False):
    """パイプライン実行メタデータ"""
    started_at: Optional[str]
    completed_at: Optional[str]
    duration_seconds: Optional[float]
    layer_timings: dict


class PipelineResultDict(TypedDict, total=False):
    """パイプライン実行結果（辞書形式）"""
    request_id: str
    success: bool
    rejected: bool
    errors: List[str]
    warnings: List[str]
    final_command: Optional[str]
    rationale: List[str]
    layers: dict  # user_request, constraint_reasoning, adjustment
    metadata: PipelineMetadata
