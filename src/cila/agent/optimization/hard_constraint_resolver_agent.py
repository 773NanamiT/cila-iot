"""
HardConstraintResolverAgent

ハード制約違反を検出した場合、ユーザーの本来の意図から逆算して、
「決して違反しない」代替案を生成。
"""

import json
import time
from typing import Dict, Any, Optional
from dataclasses import dataclass

from ..blackboard import Blackboard
from ...utils.llm_adapter import call_llm
from ...prompts.hard_constraint_resolver import build_hard_constraint_resolver_prompt


@dataclass
class HardResolverResult:
    """HardConstraintResolverAgent の出力"""
    rejection_reason: str
    intent_analysis: Dict[str, Any]
    best_alternative: Dict[str, Any]


class HardConstraintResolverAgent:
    """
    ハード制約違反を解決するエージェント。
    最良の代替案1つを返す。
    """

    def __init__(self, name: str = "HardConstraintResolverAgent"):
        self.name = name

    def process(
        self,
        hard_report: Dict[str, Any],
        intent_msg: Optional[Dict[str, Any]],
        user_command: str,
        **kwargs
    ) -> HardResolverResult:
        """
        ハード制約違反に対して、最良の代替案を生成。

        Args:
            hard_report: ハード制約違反情報
            intent_msg: ユーザー意図（Phase 1で推論済み）
            user_command: ユーザーの要求
            **kwargs: その他の情報（env, states など）

        Returns:
            HardResolverResult: 拒否理由 + 最良代替案1案
        """
        start_time = time.time()

        # ハード制約違反情報の抽出
        if hasattr(hard_report, 'violations'):
            hard_violations = hard_report.violations
            violation_reason = "Hard constraint violation detected"
        elif isinstance(hard_report, dict):
            hard_violations = hard_report.get('violations', [])
            violation_reason = hard_report.get('reason', 'Unknown')
        else:
            hard_violations = []
            violation_reason = str(hard_report)

        # ユーザー意図の抽出
        primary_goal = "Unknown"
        priorities = {"comfort": 0.5, "energy_efficiency": 0.5, "safety": 1.0}
        secondary_goals = []

        if intent_msg:
            if isinstance(intent_msg, dict):
                primary_goal = intent_msg.get('primary_goal', 'Unknown')
                priorities = intent_msg.get('priorities', priorities)
                secondary_goals = intent_msg.get('secondary_goals', [])
            elif hasattr(intent_msg, 'primary_goal'):
                primary_goal = intent_msg.primary_goal
                priorities = getattr(intent_msg, 'priorities', priorities)
                secondary_goals = getattr(intent_msg, 'secondary_goals', [])

        # LLMプロンプトの構築
        prompt = self._build_prompt(
            user_command=user_command,
            hard_violations=hard_violations,
            violation_reason=violation_reason,
            primary_goal=primary_goal,
            priorities=priorities,
            secondary_goals=secondary_goals
        )

        # LLM呼び出し
        try:
            llm_response = call_llm(prompt)
            result = self._parse_llm_response(llm_response)
        except Exception as e:
            print(f"[HardConstraintResolverAgent] LLM call failed: {e}")
            result = self._create_default_result(
                rejection_reason=violation_reason,
                primary_goal=primary_goal
            )

        # トレース記録（必要に応じて）
        duration_ms = (time.time() - start_time) * 1000
        print(f"[HardConstraintResolverAgent] Generated best alternative in {duration_ms:.1f}ms")

        return result

    def _build_prompt(
        self,
        user_command: str,
        hard_violations: list,
        violation_reason: str,
        primary_goal: str,
        priorities: dict,
        secondary_goals: list
    ) -> str:
        """LLMプロンプトを構築"""
        return build_hard_constraint_resolver_prompt(
            user_command=user_command,
            hard_violations=hard_violations,
            violation_reason=violation_reason,
            primary_goal=primary_goal,
            priorities=priorities,
            secondary_goals=secondary_goals
        )

    def _parse_llm_response(self, llm_response: str) -> HardResolverResult:
        """LLM応答をパース"""
        try:
            # JSONブロックを抽出
            json_str = self._extract_json(llm_response)
            data = json.loads(json_str)

            return HardResolverResult(
                rejection_reason=data.get("rejection_reason", "Unknown reason"),
                intent_analysis=data.get("intent_analysis", {}),
                best_alternative=data.get("best_alternative", {})
            )
        except Exception as e:
            print(f"[HardConstraintResolverAgent] Failed to parse LLM response: {e}")
            raise

    def _extract_json(self, text: str) -> str:
        """テキストからJSONを抽出"""
        # ```json ... ```形式を探す
        if "```json" in text:
            start = text.find("```json") + len("```json")
            end = text.find("```", start)
            if end > start:
                return text[start:end].strip()

        # ```...```形式を探す
        if "```" in text:
            start = text.find("```") + 3
            end = text.find("```", start)
            if end > start:
                return text[start:end].strip()

        # 直接JSONを探す
        if "{" in text and "}" in text:
            start = text.find("{")
            end = text.rfind("}") + 1
            if start >= 0 and end > start:
                return text[start:end]

        raise ValueError("No JSON found in LLM response")

    def _create_default_result(self, rejection_reason: str, primary_goal: str) -> HardResolverResult:
        """デフォルト結果を作成"""
        return HardResolverResult(
            rejection_reason=rejection_reason,
            intent_analysis={
                "primary_intent": primary_goal,
                "secondary_intents": [],
                "priority_alignment": {"comfort": 0.5, "energy_efficiency": 0.5, "safety": 1.0}
            },
            best_alternative={
                "title": "Default alternative",
                "description": "Unable to generate alternative. Please try a different request.",
                "commands": [],
                "intent_alignment_score": 0.0,
                "feasibility": False,
                "safety_level": "Unknown",
                "why_this_works": "Default fallback"
            }
        )
