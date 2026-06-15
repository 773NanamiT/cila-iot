"""
SoftConstraintResolverAgent

ソフト制約違反を検出した場合、違反を許容しながら
ユーザー要求を最適に調整。
"""

import json
import time
from typing import Dict, Any, Optional
from dataclasses import dataclass

from ..blackboard import Blackboard
from ...utils.llm_adapter import call_llm
from ...prompts.soft_constraint_resolver import build_soft_constraint_resolver_prompt


@dataclass
class SoftResolverResult:
    """SoftConstraintResolverAgent の出力"""
    base_command_accepted: bool
    adjustment_rationale: str
    adjusted_request: Dict[str, Any]


class SoftConstraintResolverAgent:
    """
    ソフト制約違反を解決するエージェント。
    ユーザー要求を基本実行しながら、違反を許容して最適に調整。
    最良の調整案1つを返す。
    """

    def __init__(self, name: str = "SoftConstraintResolverAgent"):
        self.name = name

    def process(
        self,
        soft_report: Dict[str, Any],
        intent_msg: Optional[Dict[str, Any]],
        user_command: str,
        **kwargs
    ) -> SoftResolverResult:
        """
        ソフト制約違反に対して、最良の調整案を生成。

        Args:
            soft_report: ソフト制約違反情報
            intent_msg: ユーザー意図（Phase 1で推論済み）
            user_command: ユーザーの要求
            **kwargs: その他の情報（env, states など）

        Returns:
            SoftResolverResult: 調整要求1案
        """
        start_time = time.time()

        # ソフト制約違反情報の抽出
        if hasattr(soft_report, 'violations'):
            soft_violations = soft_report.violations
            current_score = 0.5  # デフォルト値
            target_score = 0.9
            violation_severity = 'moderate'
        elif isinstance(soft_report, dict):
            soft_violations = soft_report.get('violations', [])
            current_score = soft_report.get('current_score', 0.5)
            target_score = soft_report.get('target_score', 0.9)
            violation_severity = soft_report.get('severity', 'moderate')
        else:
            soft_violations = []
            current_score = 0.5
            target_score = 0.9
            violation_severity = 'moderate'

        # ユーザー意図の抽出
        priorities = {
            "comfort": 0.5,
            "energy_efficiency": 0.5,
            "safety": 1.0,
            "convenience": 0.5,
            "privacy": 0.5
        }

        if intent_msg:
            if isinstance(intent_msg, dict):
                priorities = intent_msg.get('priorities', priorities)
            elif hasattr(intent_msg, 'priorities'):
                priorities = getattr(intent_msg, 'priorities', priorities)

        # LLMプロンプトの構築
        prompt = self._build_prompt(
            user_command=user_command,
            soft_violations=soft_violations,
            current_score=current_score,
            target_score=target_score,
            violation_severity=violation_severity,
            priorities=priorities
        )

        # LLM呼び出し
        try:
            llm_response = call_llm(prompt)
            result = self._parse_llm_response(llm_response)
        except Exception as e:
            print(f"[SoftConstraintResolverAgent] LLM call failed: {e}")
            result = self._create_default_result()

        # トレース記録（必要に応じて）
        duration_ms = (time.time() - start_time) * 1000
        print(f"[SoftConstraintResolverAgent] Generated best adjustment in {duration_ms:.1f}ms")

        return result

    def _build_prompt(
        self,
        user_command: str,
        soft_violations: list,
        current_score: float,
        target_score: float,
        violation_severity: str,
        priorities: dict
    ) -> str:
        """LLMプロンプトを構築"""
        return build_soft_constraint_resolver_prompt(
            user_command=user_command,
            soft_violations=soft_violations,
            current_score=current_score,
            target_score=target_score,
            violation_severity=violation_severity,
            priorities=priorities
        )

    def _parse_llm_response(self, llm_response: str) -> SoftResolverResult:
        """LLM応答をパース"""
        try:
            json_str = self._extract_json(llm_response)
            data = json.loads(json_str)

            return SoftResolverResult(
                base_command_accepted=data.get("base_command_accepted", True),
                adjustment_rationale=data.get("adjustment_rationale", ""),
                adjusted_request=data.get("adjusted_request", {})
            )
        except Exception as e:
            print(f"[SoftConstraintResolverAgent] Failed to parse LLM response: {e}")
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

    def _create_default_result(self) -> SoftResolverResult:
        """デフォルト結果を作成"""
        return SoftResolverResult(
            base_command_accepted=True,
            adjustment_rationale="Unable to generate optimal adjustment. Using default.",
            adjusted_request={
                "title": "Default adjustment",
                "description": "Standard soft constraint mitigation",
                "additional_commands": [],
                "estimated_soft_score_after": 0.5,
                "violation_acceptable": True,
                "priority_alignment": {"comfort": 0.5, "energy_efficiency": 0.5, "safety": 1.0},
                "why_effective": "Default fallback"
            }
        )
