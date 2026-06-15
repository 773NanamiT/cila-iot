"""
ConsistencyConstraintResolverAgent

整合性制約違反を検出した場合、矛盾を解消するための
制御指示を生成。
"""

import json
import time
from typing import Dict, Any, Optional
from dataclasses import dataclass

from ..blackboard import Blackboard
from ...utils.llm_adapter import call_llm
from ...prompts.consistency_constraint_resolver import build_consistency_constraint_resolver_prompt


@dataclass
class ConsResolverResult:
    """ConsistencyConstraintResolverAgent の出力"""
    inconsistencies_identified: list
    root_cause_analysis: str
    best_resolution: Dict[str, Any]


class ConsistencyConstraintResolverAgent:
    """
    整合性制約違反を解決するエージェント。
    矛盾を解消する最良の制御指示を生成。
    """

    def __init__(self, name: str = "ConsistencyConstraintResolverAgent"):
        self.name = name

    def process(
        self,
        cons_report: Dict[str, Any],
        intent_msg: Optional[Dict[str, Any]],
        user_command: str,
        **kwargs
    ) -> ConsResolverResult:
        """
        整合性制約違反に対して、最良の解決案を生成。

        Args:
            cons_report: 整合性制約違反情報
            intent_msg: ユーザー意図（Phase 1で推論済み）
            user_command: ユーザーの要求
            **kwargs: その他の情報（current_commands など）

        Returns:
            ConsResolverResult: 矛盾解消案1案
        """
        start_time = time.time()

        # 整合性制約違反情報の抽出
        if hasattr(cons_report, 'inconsistencies'):
            inconsistencies = cons_report.inconsistencies
            root_causes = []
            current_commands = kwargs.get('current_commands', []) if kwargs else []
        elif isinstance(cons_report, dict):
            inconsistencies = cons_report.get('inconsistencies', [])
            root_causes = cons_report.get('root_causes', [])
            current_commands = kwargs.get('current_commands', []) if kwargs else []
        else:
            inconsistencies = []
            root_causes = []
            current_commands = []

        # LLMプロンプトの構築
        prompt = self._build_prompt(
            user_command=user_command,
            inconsistencies=inconsistencies,
            root_causes=root_causes,
            current_commands=current_commands
        )

        # LLM呼び出し
        try:
            llm_response = call_llm(prompt)
            result = self._parse_llm_response(llm_response)
        except Exception as e:
            print(f"[ConsistencyConstraintResolverAgent] LLM call failed: {e}")
            result = self._create_default_result(inconsistencies=inconsistencies)

        # トレース記録（必要に応じて）
        duration_ms = (time.time() - start_time) * 1000
        print(f"[ConsistencyConstraintResolverAgent] Generated best resolution in {duration_ms:.1f}ms")

        return result

    def _build_prompt(
        self,
        user_command: str,
        inconsistencies: list,
        root_causes: list,
        current_commands: list
    ) -> str:
        """LLMプロンプトを構築"""
        # intent_msg が渡されない場合のダミー
        intent_msg = {"primary_goal": "User intent", "secondary_goals": []}
        
        return build_consistency_constraint_resolver_prompt(
            user_command=user_command,
            inconsistencies=inconsistencies,
            root_causes=root_causes,
            current_commands=current_commands,
            user_intent=intent_msg
        )

    def _parse_llm_response(self, llm_response: str) -> ConsResolverResult:
        """LLM応答をパース"""
        try:
            json_str = self._extract_json(llm_response)
            data = json.loads(json_str)

            return ConsResolverResult(
                inconsistencies_identified=data.get("inconsistencies_identified", []),
                root_cause_analysis=data.get("root_cause_analysis", ""),
                best_resolution=data.get("best_resolution", {})
            )
        except Exception as e:
            print(f"[ConsistencyConstraintResolverAgent] Failed to parse LLM response: {e}")
            raise

    def _extract_json(self, text: str) -> str:
        """テキストからJSONを抽出"""
        if "```json" in text:
            start = text.find("```json") + len("```json")
            end = text.find("```", start)
            if end > start:
                return text[start:end].strip()

        if "```" in text:
            start = text.find("```") + 3
            end = text.find("```", start)
            if end > start:
                return text[start:end].strip()

        if "{" in text and "}" in text:
            start = text.find("{")
            end = text.rfind("}") + 1
            if start >= 0 and end > start:
                return text[start:end]

        raise ValueError("No JSON found in LLM response")

    def _create_default_result(self, inconsistencies: list) -> ConsResolverResult:
        """デフォルト結果を作成"""
        return ConsResolverResult(
            inconsistencies_identified=inconsistencies,
            root_cause_analysis="Unable to analyze. Using default resolution.",
            best_resolution={
                "pattern": "Default resolution",
                "description": "Standard consistency resolution",
                "modified_commands": [],
                "additional_instructions": [],
                "why_this_resolves": "Default fallback",
                "intent_alignment": 0.5
            }
        )
