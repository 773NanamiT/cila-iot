"""
LLMプロンプト関数集

各エージェントが使用するLLMプロンプトを一元管理
"""

# プロンプト生成関数
from .intent_extraction import build_intent_extraction_prompt
from .command_parser import build_command_parser_prompt
from .consistency_constraint import build_consistency_constraint_prompt, build_consistency_constraint_system_prompt
from .resolution_general import build_general_resolution_prompt, build_resolution_system_prompt
from .hard_constraint_resolver import build_hard_constraint_resolver_prompt
from .soft_constraint_resolver import build_soft_constraint_resolver_prompt
from .consistency_constraint_resolver import build_consistency_constraint_resolver_prompt

# 後方互換性用定数
from .intent_extraction import INTENT_EXTRACTION_PROMPT
from .command_parser import COMMAND_PARSER_PROMPT
from .consistency_constraint import CONSISTENCY_CONSTRAINT_PROMPT, CONSISTENCY_CONSTRAINT_SYSTEM_PROMPT
from .resolution_general import GENERAL_RESOLUTION_SYSTEM_PROMPT

__all__ = [
    # プロンプト生成関数
    'build_intent_extraction_prompt',
    'build_command_parser_prompt',
    'build_consistency_constraint_prompt',
    'build_consistency_constraint_system_prompt',
    'build_general_resolution_prompt',
    'build_resolution_system_prompt',
    'build_hard_constraint_resolver_prompt',
    'build_soft_constraint_resolver_prompt',
    'build_consistency_constraint_resolver_prompt',
    # 後方互換性用定数
    'INTENT_EXTRACTION_PROMPT',
    'COMMAND_PARSER_PROMPT',
    'CONSISTENCY_CONSTRAINT_PROMPT',
    'CONSISTENCY_CONSTRAINT_SYSTEM_PROMPT',
    'GENERAL_RESOLUTION_SYSTEM_PROMPT',
]
