"""
agent/ - エージェントシステム統合モジュール

CILA-IoT のマルチエージェント型制約推論フレームワーク。
Blackboard パターンを用いた3フェーズパイプライン。

フォルダ構成：
  1. blackboard/            - メッセージバス基盤
     ├─ messages.py         - Pydantic メッセージ型定義
     └─ blackboard.py       - Pub/Sub エンジン

  2. understanding/         - 理解・解析フェーズ
     ├─ user_request_agent.py
     ├─ context_collector_agent.py
     ├─ command_parser_agent.py
     ├─ intent_extractor_agent.py
     └─ understanding_aggregator.py

  3. constraint_reasoning/  - 制約推論フェーズ
     ├─ hard_constraint_agent.py
     ├─ soft_constraint_agent.py
     ├─ cons_constraint_agent.py
     ├─ constraint_reasoning_agent.py
     └─ constraint_adjudicator.py

  4. optimization/          - 最適化・選択フェーズ
     ├─ adjustment_request_agent.py
     ├─ recommendation_agent.py
     ├─ recursive_optimization_agent.py
     └─ plan_selector.py

統合オーケストレーション：
  - orchestration/          - パイプラインオーケストレータ
     └─ pipeline.py         - CILAPipeline（Blackboard ベース）

互換性保持：
  - pipeline.py             - ラッパー（orchestration からの再エクスポート）
"""

# Blackboard Infrastructure
from .blackboard import Blackboard

# Understanding Phase: User Request Parsing & Intent Extraction
from .understanding import (
    UserRequestAgent,
    ContextCollectorAgent,
    CommandParserAgent,
    IntentExtractorAgent,
    UnderstandingAggregator,
)

# Constraint Reasoning Phase: Hard / Soft / Consistency Evaluation
from .constraint_reasoning import (
    HardConstraintAgent,
    SoftConstraintAgent,
    ConsConstraintAgent,
    ConstraintReasoningAgent,
    ConstraintAdjudicator,
)

# Optimization Phase: Plan Generation, Optimization & Selection
from .optimization import (
    AdjustmentRequestAgent,
    RecommendationAgent,
    RecursiveOptimizationAgent,
    PlanSelector,
)

# Pipeline Orchestrator
from .orchestration import CILAPipeline, PipelineResult

__all__ = [
    # Blackboard
    "Blackboard",
    # Understanding Phase
    "UserRequestAgent",
    "ContextCollectorAgent",
    "CommandParserAgent",
    "IntentExtractorAgent",
    "UnderstandingAggregator",
    # Constraint Reasoning Phase
    "HardConstraintAgent",
    "SoftConstraintAgent",
    "ConsConstraintAgent",
    "ConstraintReasoningAgent",
    "ConstraintAdjudicator",
    # Optimization Phase
    "AdjustmentRequestAgent",
    "RecommendationAgent",
    "RecursiveOptimizationAgent",
    "PlanSelector",
    # Pipeline
    "CILAPipeline",
    "PipelineResult",
]
