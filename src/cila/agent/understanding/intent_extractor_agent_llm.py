"""
Round 1: IntentExtractorAgent - LLM-based Implementation

ユーザーの意図・目的をLLMを使って抽出。
"""

import json
import time
from typing import Any, Dict, List

from ...utils.llm_adapter import call_llm
from ..blackboard import Blackboard, IntentMsg


def build_intent_extraction_prompt_llm(user_request: str, context: str = "") -> str:
    """
    IntentExtractorAgent (LLM版) 用プロンプトを生成
    
    Args:
        user_request: ユーザーのリクエスト文字列
        context: コンテキスト情報（オプション）
    
    Returns:
        フォーマット済みプロンプト文字列
    """
    return f"""
You are an intelligent intent analyzer for IoT control systems.

Analyze the user's request and extract their primary and secondary goals, priorities, and any constraints implied in the request.

User Request: {user_request}
Context: {context}

Extract:
1. primary_goal: Main goal in one sentence
2. secondary_goals: List of secondary goals (if any)
3. priorities: Dictionary of priority scores for different aspects (comfort, energy_efficiency, safety, convenience, privacy)
4. constraints_from_intent: Any constraints or preferences mentioned

Respond in JSON format:
{{
  "primary_goal": "...",
  "secondary_goals": ["...", "..."],
  "priorities": {{
    "comfort": 0.0-1.0,
    "energy_efficiency": 0.0-1.0,
    "safety": 0.0-1.0,
    "convenience": 0.0-1.0,
    "privacy": 0.0-1.0
  }},
  "constraints_from_intent": {{
    "key": "value"
  }}
}}
"""


class IntentExtractorAgent:
    """
    LLMを使ってユーザーの意図を抽出。
    """

    def __init__(self, name: str = "IntentExtractorAgent"):
        self.name = name

    def process(
        self, blackboard: Blackboard, trace_id: str, context: Dict[str, Any] = None
    ) -> IntentMsg:
        """
        意図を抽出。

        Args:
            blackboard: Blackboard インスタンス
            trace_id: トレースID
            context: 追加のコンテキスト情報

        Returns:
            IntentMsg
        """
        start_time = time.time()

        if context is None:
            context = {}

        # Blackboard から ParsedCmdMsg と NormalizedReqMsg を読む
        parsed_cmd = blackboard.read("ParsedCmdMsg", trace_id)
        normalized_req = blackboard.read("NormalizedReqMsg", trace_id)

        user_request = ""
        if normalized_req:
            user_request = normalized_req.normalized_text

        # LLMを使って意図を抽出
        try:
            intent_data = self._extract_intent_with_llm(user_request, context)
            primary_goal = intent_data.get("primary_goal", "Fulfill user request")
            secondary_goals = intent_data.get("secondary_goals", [])
            priorities = intent_data.get("priorities", {})
            constraints_from_intent = intent_data.get("constraints_from_intent", {})
        except Exception as e:
            # フォールバック
            print(f"[IntentExtractorAgent] Error extracting intent: {e}")
            primary_goal = "Fulfill user request"
            secondary_goals = []
            priorities = {"primary": 1.0, "secondary": 0.5}
            constraints_from_intent = {}

        msg = IntentMsg(
            trace_id=trace_id,
            producer=self.name,
            round=1,
            primary_goal=primary_goal,
            secondary_goals=secondary_goals,
            priorities=priorities,
            constraints_from_intent=constraints_from_intent,
        )

        blackboard.publish(msg)

        # トレース記録
        duration_ms = (time.time() - start_time) * 1000
        blackboard.log_agent_execution(
            self.name,
            1,
            {
                "action": "extract_intent",
                "primary_goal": primary_goal,
            },
            duration_ms,
        )

        return msg

    def _extract_intent_with_llm(
        self, user_request: str, context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        LLMを使ってユーザーの意図を抽出。

        Args:
            user_request: ユーザーのリクエスト
            context: コンテキスト情報

        Returns:
            意図分析結果
        """
        context_str = json.dumps(context, ensure_ascii=False, indent=2) if context else "{}"

        prompt = build_intent_extraction_prompt_llm(
            user_request=user_request,
            context=context_str,
        )

        try:
            response = call_llm(
                prompt=prompt,
                model="gpt-4.1-nano",
                temperature=0.3,
            )

            result = json.loads(response)

            return {
                "primary_goal": result.get("primary_goal", "Fulfill user request"),
                "secondary_goals": result.get("secondary_goals", []),
                "priorities": result.get(
                    "priorities",
                    {
                        "comfort": 0.5,
                        "energy_efficiency": 0.3,
                        "safety": 0.8,
                        "convenience": 0.6,
                        "privacy": 0.7,
                    },
                ),
                "constraints_from_intent": result.get("constraints_from_intent", {}),
            }
        except (json.JSONDecodeError, KeyError) as e:
            print(f"[IntentExtractorAgent] Failed to parse LLM response: {e}")
            raise
