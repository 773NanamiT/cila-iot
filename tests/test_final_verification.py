#!/usr/bin/env python3
"""最終確認: IntentExtractorAgentのLLM使用確認"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from cila.agent.orchestration.pipeline import CILAPipeline


def test_intent_extractor_agent_uses_llm_in_all_configs():
    configs = [
        {"use_llm_command_parsing": False, "name": "デフォルト設定"},
        {"use_llm_command_parsing": True, "name": "LLM最大利用"},
    ]

    for config in configs:
        pipeline = CILAPipeline(**{k: v for k, v in config.items() if k != "name"})
        assert pipeline.intent_extractor_agent.use_llm, (
            f"IntentExtractorAgent should use LLM in config: {config['name']}"
        )
