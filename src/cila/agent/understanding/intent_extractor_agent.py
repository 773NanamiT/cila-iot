"""
Round 1: IntentExtractorAgent

ユーザーの意図・目的をLLMを使って抽出。
"""

import json
import time
from typing import Any, Dict

from ..blackboard import Blackboard, IntentMsg

try:
    from ...utils.llm_adapter import call_llm
    LLM_AVAILABLE = True
except ImportError:
    LLM_AVAILABLE = False

from ...prompts.intent_extraction import build_intent_extraction_prompt


class IntentExtractorAgent:
    """
    LLMを使ってユーザーの意図を抽出。
    常にLLMを使用します。
    """

    def __init__(self, name: str = "IntentExtractorAgent"):
        self.name = name
        self.use_llm = True  # 常にLLMを使用

    def process(self, blackboard: Blackboard, trace_id: str) -> IntentMsg:
        """
        意図を抽出。

        Args:
            blackboard: Blackboard インスタンス
            trace_id: トレースID

        Returns:
            IntentMsg
        """
        start_time = time.time()

        # Blackboard から ParsedCmdMsg と NormalizedReqMsg を読む
        parsed_cmd = blackboard.read("ParsedCmdMsg", trace_id)
        normalized_req = blackboard.read("NormalizedReqMsg", trace_id)

        user_request = ""
        if normalized_req:
            user_request = normalized_req.normalized_text

        # LLMを使って意図を抽出
        if self.use_llm and user_request:
            try:
                intent_data = self._extract_intent_with_llm(user_request)
                primary_goal = intent_data.get("primary_goal", "Fulfill user request")
                secondary_goals = intent_data.get("secondary_goals", [])
                priorities = intent_data.get("priorities", self._default_priorities())
                constraints_from_intent = intent_data.get("constraints_from_intent", {})
            except Exception as e:
                # フォールバック
                print(f"[IntentExtractorAgent] Error extracting intent with LLM: {e}")
                primary_goal = "Fulfill user request"
                secondary_goals = []
                priorities = self._default_priorities()
                constraints_from_intent = {}
        else:
            # デフォルト値
            primary_goal = "Fulfill user request"
            secondary_goals = []
            priorities = self._default_priorities()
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
                "use_llm": self.use_llm,
            },
            duration_ms,
        )

        return msg

    def _validate_intent_result(self, result: Dict[str, Any]) -> tuple[bool, str]:
        """
        IntentExtractorのLLM出力をバリデーション
        
        Args:
            result: LLMから返された意図分析結果
            
        Returns:
            (is_valid, error_message)
        """
        # primary_goalの検証
        if not result.get("primary_goal"):
            return False, "primary_goal is missing or empty"
        
        # prioritiesの検証
        priorities = result.get("priorities", {})
        required_keys = ["comfort", "energy_efficiency", "safety", "convenience", "privacy"]
        
        for key in required_keys:
            if key not in priorities:
                return False, f"Missing priority key: {key}"
            
            value = priorities[key]
            if not isinstance(value, (int, float)):
                return False, f"Priority '{key}' must be numeric, got {type(value).__name__}"
            
            if not (0.0 <= value <= 1.0):
                return False, f"Priority '{key}' must be in range [0.0, 1.0], got {value}"
        
        # secondary_goalsの検証（オプショナルだが、存在する場合はリストであるべき）
        if "secondary_goals" in result and not isinstance(result["secondary_goals"], list):
            return False, "secondary_goals must be a list"
        
        return True, ""

    def _extract_intent_with_llm(self, user_request: str) -> Dict[str, Any]:
        """
        LLMを使ってユーザーの意図を抽出。

        Args:
            user_request: ユーザーのリクエスト

        Returns:
            意図分析結果
        """
        prompt = build_intent_extraction_prompt(user_request)

        response = ""
        try:
            response = call_llm(
                prompt=prompt,
                model="gpt-4.1-nano",
                temperature=0.3,
                max_tokens=2000,
            )

            # LLM応答から```json```ブロックを抽出
            if "```json" in response:
                json_start = response.find("```json") + len("```json")
                json_end = response.find("```", json_start)
                response = response[json_start:json_end].strip()
            elif "```" in response:
                json_start = response.find("```") + len("```")
                json_end = response.find("```", json_start)
                response = response[json_start:json_end].strip()
            
            result = json.loads(response)
            
            # 正規化されたレスポンス
            normalized_result = {
                "primary_goal": result.get("primary_goal", "Fulfill user request"),
                "secondary_goals": result.get("secondary_goals", []),
                "priorities": result.get("priorities", self._default_priorities()),
                "constraints_from_intent": result.get("constraints_from_intent", {}),
            }
            
            # バリデーション
            is_valid, error_msg = self._validate_intent_result(normalized_result)
            if not is_valid:
                print(f"[IntentExtractorAgent] Validation failed: {error_msg}")
                print(f"[IntentExtractorAgent] Falling back to default values")
                return {
                    "primary_goal": "Fulfill user request",
                    "secondary_goals": [],
                    "priorities": self._default_priorities(),
                    "constraints_from_intent": {},
                }
            
            return normalized_result
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            print(f"[IntentExtractorAgent] Failed to parse LLM response: {e}")
            if response:
                print(f"[IntentExtractorAgent] Full response:\n{response}")
            return {
                "primary_goal": "Fulfill user request",
                "secondary_goals": [],
                "priorities": self._default_priorities(),
                "constraints_from_intent": {},
            }

    def _default_priorities(self) -> Dict[str, float]:
        """デフォルトの優先度を返す"""
        return {
            "comfort": 0.5,
            "energy_efficiency": 0.3,
            "safety": 0.8,
            "convenience": 0.6,
            "privacy": 0.7,
        }
