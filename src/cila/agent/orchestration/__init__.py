"""
Orchestration layer: Multi-agent orchestration and pipeline management.

CILAPipeline: Blackboard-based Multi-Agent Orchestrator
- Round 1: Understanding phase
- Round 2: Constraint Reasoning phase
- Round 3: Adjustment & Optimization phase
- Round 4: Execution & Finalization (future)
"""

from .pipeline import CILAPipeline, PipelineResult

__all__ = [
    "CILAPipeline",
    "PipelineResult",
]
