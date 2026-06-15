"""
UserCommandAgent: ユーザ要求（自然言語）をコマンド配列に変換するエージェント
"""
from typing import Optional, List, Dict, Any
from .parser.parser_llm_client import call_parser_llm

class UserCommandAgent:
    def __init__(self, llm_backend: str = "gpt-4.1-nano"):
        self.llm_backend = llm_backend
        self._history = []
        self._last_explanation = ""

    def parse_command(self, prompt: str, devices: Optional[Dict[str, Any]] = None, action_catalog: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        ユーザ要求（自然言語）をコマンド配列に変換
        履歴・説明も記録
        """
        result = call_parser_llm(prompt, devices=devices, action_catalog=action_catalog)
        self._history.append({
            "prompt": prompt,
            "result": result
        })
        # 説明生成（失敗時や曖昧な場合）
        if isinstance(result, dict) and "raw_text" in result:
            self._last_explanation = f"解析失敗: {result['raw_text']}"
            return []
        self._last_explanation = "解析成功"
        return result if isinstance(result, list) else [result]

    def get_history(self) -> List[Dict[str, Any]]:
        return self._history

    def explain_last(self) -> str:
        return self._last_explanation
