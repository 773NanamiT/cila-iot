"""
Pipeline wrapper for backward compatibility.

This module re-exports CILAPipeline and PipelineResult from the orchestration layer.
The actual implementation is in orchestration/pipeline.py.

推奨される使用方法：
  from src.cila.agent.orchestration import CILAPipeline, PipelineResult
  # または
  from src.cila.agent import CILAPipeline, PipelineResult (このラッパー経由)
"""

from .orchestration import CILAPipeline, PipelineResult

__all__ = ["CILAPipeline", "PipelineResult"]
