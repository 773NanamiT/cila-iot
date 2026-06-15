#!/usr/bin/env python3
"""改善実施後の確認テスト"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from cila.agent.orchestration.pipeline import CILAPipeline

def test_pipeline_configuration_improvements():
    """改善内容の確認: パラメータ受理とエージェント設定。"""
    pipeline1 = CILAPipeline(use_llm_command_parsing=False)
    assert pipeline1.use_llm_command_parsing is False
    assert pipeline1.command_parser_agent.use_llm is False

    pipeline2 = CILAPipeline(use_llm_command_parsing=True)
    assert pipeline2.use_llm_command_parsing is True
    assert pipeline2.command_parser_agent.use_llm is True

    # IntentExtractorAgent は常にLLMを利用する設計
    assert pipeline1.intent_extractor_agent.use_llm is True

    # 旧モジュールが import できないことを確認
    try:
        from cila.agent.understanding import command_parser_agent_llm  # type: ignore
        assert False, "command_parser_agent_llm should not be importable"
    except ImportError:
        assert True
