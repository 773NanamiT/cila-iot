"""
Round 2: SoftConstraintAgent

ソフト制約の評価：快適性、省エネ、ユーザ嗜好のスコアリング。
LLM が外部ツール constraints.soft.tool を呼び出して判定する。
"""

from __future__ import annotations

import json
import os
import re
import time
from typing import Dict, Any, List

from ..blackboard import Blackboard, SoftReportMsg, TaskSpecMsg
from ...constraints.soft.tool import evaluate_soft_constraints
from ...utils.llm_usage_tracker import add_usage

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OpenAI = None
    OPENAI_AVAILABLE = False


class SoftConstraintAgent:
    """
    ソフト制約の評価：快適性、省エネ、ユーザ嗜好のスコアリング。
    外部の constraints.soft ツール から評価ロジックを呼び出す。
    """

    def __init__(self, name: str = "SoftConstraintAgent", multi_device_mode: str = "first_only"):
        self.name = name
        # ソフト制約ルール（context から取得することも可能）
        self.soft_rules: List[Dict[str, Any]] = []
        # 複数デバイス処理モード: "first_only", "sequential", "parallel"
        self.multi_device_mode = multi_device_mode

    def evaluate(self, blackboard: Blackboard, trace_id: str, task_spec: TaskSpecMsg) -> SoftReportMsg:
        """
        ソフト制約を評価。
        外部ツール constraints.soft.tool を利用した評価。

        Args:
            blackboard: Blackboard インスタンス
            trace_id: トレースID
            task_spec: TaskSpecMsg

        Returns:
            SoftReportMsg
        """
        start_time = time.time()
        commands = self._get_all_commands(task_spec)
        has_multi_commands = len(commands) > 1

        if self.multi_device_mode == "first_only" and has_multi_commands:
            print(
                f"[SoftConstraintAgent] Detected {len(commands)} commands while mode=first_only. "
                "Auto-switching to multi-device evaluation."
            )
            return self._evaluate_multi_device(blackboard, trace_id, task_spec, start_time)

        # 複数デバイス処理モードに応じて評価
        if self.multi_device_mode in ("sequential", "parallel"):
            return self._evaluate_multi_device(blackboard, trace_id, task_spec, start_time)
        else:
            # デフォルト: 最初のデバイスのみ評価
            return self._evaluate_first_only(blackboard, trace_id, task_spec, start_time)

    def _evaluate_first_only(self, blackboard: Blackboard, trace_id: str, task_spec: TaskSpecMsg, start_time: float) -> SoftReportMsg:
        """最初のデバイスのみを評価"""
        want_dev = self._extract_device(task_spec)
        want_act = self._extract_action(task_spec)
        context = self._build_context(task_spec)
        evaluation = self._evaluate_soft_tool(want_dev, want_act, context)
        violations = list(evaluation.get("violations", []))
        improvement_opportunities = list(evaluation.get("improvement_opportunities", []))

        # 1つでも違反があれば is_satisfied = False に統一
        is_satisfied = len(violations) == 0
        msg = SoftReportMsg(
            trace_id=trace_id,
            producer=self.name,
            round=2,
            is_satisfied=is_satisfied,
            violations=violations,
            improvement_opportunities=improvement_opportunities,
        )

        blackboard.publish(msg)

        # トレース記録
        duration_ms = (time.time() - start_time) * 1000
        blackboard.log_agent_execution(
            self.name,
            2,
            {
                "is_satisfied": bool(evaluation.get("is_satisfied", not violations)),
                "violations": len(violations),
                "tool": evaluation.get("evaluation_source", "constraints.soft.tool"),
            },
            duration_ms,
        )

        return msg

    def _extract_device(self, task_spec: TaskSpecMsg) -> str:
        """TaskSpec から device を抽出（ヒューリスティック対応）"""
        if task_spec.parsed_commands and task_spec.parsed_commands.commands:
            cmd = task_spec.parsed_commands.commands[0]
            dev = cmd.get("device")
            if dev:
                return dev
            # Fallback: check text for common device names
            text = (cmd.get("text") or "").lower()
            if "カメラ" in text or "camera" in text:
                return "camera"
            if "マイク" in text or "micro" in text:
                return "microphone"
            if "ドア" in text or "door" in text:
                return "door_lock"
            if "窓" in text or "window" in text:
                return "window"
            if "除湿" in text or "dehumid" in text:
                return "dehumidifier"
            if "加湿" in text or "humid" in text:
                return "humidifier"
            if "照明" in text or "light" in text or "ライト" in text:
                return "light"
            if "エアコン" in text or "aircon" in text or "air_conditioner" in text:
                return "aircon"
        return "unknown"

    def _extract_action(self, task_spec: TaskSpecMsg) -> str:
        """TaskSpec から action を抽出（ヒューリスティック対応）"""
        if task_spec.parsed_commands and task_spec.parsed_commands.commands:
            cmd = task_spec.parsed_commands.commands[0]
            act = cmd.get("action")
            if act:
                return act
            # Fallback: check text for common actions
            text = (cmd.get("text") or "").lower()
            
            # デバイス固有のアクション推論
            device = self._extract_device(task_spec)
            
            # カメラ関連：「見せて」「確認」「映して」などはonとして扱う
            if device == "camera":
                if any(tok in text for tok in ["見せ", "確認", "映", "撮", "チェック", "show", "view", "see"]):
                    return "on"
            
            if any(tok in text for tok in ["使いたい", "つけ", "オン", "on", "start", "enable"]):
                return "on"
            if any(tok in text for tok in ["施錠", "lock", "閉め", "close"]):
                return "lock"
            if any(tok in text for tok in ["開け", "open"]):
                return "open"
        return "unknown"

    def _build_context(self, task_spec: TaskSpecMsg) -> Dict[str, Any]:
        """TaskSpec から評価用コンテキストを構築（env/stateも取り込む）"""
        context: Dict[str, Any] = {}
        if task_spec.parsed_commands and task_spec.parsed_commands.commands:
            context.update(task_spec.parsed_commands.commands[0])
        # ContextMsg があれば environment_state を取り込む
        try:
            if task_spec.context and getattr(task_spec.context, "environment_state", None):
                for k, v in task_spec.context.environment_state.items():
                    context[k.lower()] = v
        except Exception:
            pass
        return context

    def set_soft_rules(self, rules: List[Dict[str, Any]]) -> None:
        """ソフト制約ルールを設定"""
        self.soft_rules = rules

    def _evaluate_multi_device(self, blackboard: Blackboard, trace_id: str, task_spec: TaskSpecMsg, start_time: float) -> SoftReportMsg:
        """複数デバイスを評価（sequential/parallel共通）"""
        all_violations = []
        all_improvement_opportunities = []
        
        # 全てのデバイスコマンドを取得
        commands = self._get_all_commands(task_spec)
        
        # デバイスが1つの場合は通常の評価にフォールバック
        if len(commands) <= 1:
            return self.evaluate(blackboard, trace_id, task_spec)
        
        print(f"\n[SoftConstraintAgent] Multi-device mode: Evaluating {len(commands)} devices")
        
        for idx, cmd in enumerate(commands):
            device = cmd.get("device", "unknown")
            action = cmd.get("action", "unknown")
            
            violations = self._evaluate_single_device(device, action, task_spec)
            
            if violations:
                all_violations.extend(violations)
        
        # 1つでも違反があれば is_satisfied = False に統一
        is_satisfied = len(all_violations) == 0
        
        msg = SoftReportMsg(
            trace_id=trace_id,
            producer=self.name,
            round=2,
            violations=all_violations,
            improvement_opportunities=all_improvement_opportunities,
            is_satisfied=is_satisfied,
        )
        
        blackboard.publish(msg)
        
        duration_ms = (time.time() - start_time) * 1000
        blackboard.log_agent_execution(
            self.name,
            2,
            {
                "mode": self.multi_device_mode,
                "devices_evaluated": len(commands),
                "violations": len(all_violations),
                "is_satisfied": is_satisfied,
            },
            duration_ms,
        )
        
        return msg

    def _get_all_commands(self, task_spec: TaskSpecMsg) -> List[Dict[str, Any]]:
        """TaskSpecから全てのコマンドを取得"""
        if task_spec.parsed_commands and task_spec.parsed_commands.commands:
            return task_spec.parsed_commands.commands
        return []

    def _evaluate_single_device(self, device: str, action: str, task_spec: TaskSpecMsg) -> List[Dict[str, Any]]:
        """単一デバイスを評価"""
        context = self._build_context(task_spec)
        return list(self._evaluate_soft_tool(device, action, context).get("violations", []))

    def _evaluate_soft_tool(self, device: Any, action: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Soft constraint tool path with LLM orchestration and safe fallback."""
        mode = os.getenv("CILA_SOFT_AGENT_MODE", "tool").lower()

        if mode in {"zero_shot", "llm_direct", "direct_llm"}:
            try:
                print("[SoftConstraintAgent] Path: LLM zero-shot direct inference")
                return self._invoke_llm_direct(device, action, context)
            except Exception as error:
                print(f"[SoftConstraintAgent] LLM direct path failed, falling back to direct tool execution: {error}")

        if self._should_use_llm_tool():
            try:
                model = os.getenv("CILA_SOFT_LLM_MODEL", "gpt-4.1-nano")
                print(f"[SoftConstraintAgent] Path: LLM agent tool-calling -> evaluate_soft_constraints (model={model})")
                result = self._invoke_llm_tool(device, action, context)
                if result.get("llm_tool_used"):
                    print("[SoftConstraintAgent] Result: LLM agent invoked external soft-constraint tool")
                return result
            except Exception as error:
                print(f"[SoftConstraintAgent] LLM tool path failed, falling back to direct tool execution: {error}")

        print("[SoftConstraintAgent] Path: Direct tool execution -> evaluate_soft_constraints")
        return evaluate_soft_constraints(device=device, action=action, context=context, rules=self.soft_rules)

    def _invoke_llm_direct(self, device: Any, action: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Run soft-constraint decision via direct zero-shot LLM backend (no tool-calling)."""
        from evaluation.cli.ablation.soft_llm_client import detect_soft_via_llm

        env_state = context.get("env") if isinstance(context.get("env"), dict) else context
        state_map = context.get("state") if isinstance(context.get("state"), dict) else context
        llm_result = detect_soft_via_llm(device, action, env_state, state_map, self.soft_rules)
        violated = bool(llm_result.get("conflict", False))
        reason = str(llm_result.get("reason", ""))

        violations: List[Dict[str, Any]] = []
        improvement_opportunities: List[Dict[str, Any]] = []
        if violated:
            violation = {
                "type": "soft",
                "rule_id": "LLM_DIRECT",
                "description": reason or "Soft constraint violation detected by LLM direct inference",
                "recommendation": "",
                "device": str(device),
                "action": action,
            }
            violations.append(violation)
            improvement_opportunities.append(violation)

        return {
            "violated": violated,
            "is_satisfied": not violated,
            "reason": reason,
            "violations": violations,
            "improvement_opportunities": improvement_opportunities,
            "debug_info": {"mode": "llm_direct_zero_shot"},
            "evaluation_source": "llm_direct_zero_shot",
            "llm_tool_used": False,
        }

    def _should_use_llm_tool(self) -> bool:
        mode = os.getenv("CILA_SOFT_AGENT_MODE", "tool").lower()
        if mode in {"direct", "src"}:
            return False
        if not OPENAI_AVAILABLE:
            return False
        if not os.getenv("OPENAI_API_KEY"):
            return False
        return True

    def _invoke_llm_tool(self, device: Any, action: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Ask the LLM to call the soft tool, then let the LLM return final JSON from tool output."""
        if OpenAI is None:
            raise RuntimeError("openai package is not available")

        client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        model = os.getenv("CILA_SOFT_LLM_MODEL", "gpt-4.1-nano")
        payload = {
            "device": device,
            "action": action,
            "context": context,
            "rules": self.soft_rules,
        }

        initial_messages = [
            {
                "role": "system",
                "content": (
                    "あなたはスマートホームのソフト制約評価エージェントです。"
                    " 必ず外部ツール evaluate_soft_constraints を呼び出し、"
                    "その結果のみを根拠に判定してください。"
                ),
            },
            {
                "role": "user",
                "content": json.dumps(payload, ensure_ascii=False),
            },
        ]

        response = client.chat.completions.create(
            model=model,
            messages=initial_messages,
            tools=[self._soft_tool_schema()],
            tool_choice={"type": "function", "function": {"name": "evaluate_soft_constraints"}},
            temperature=0,
        )
        usage_obj = getattr(response, "usage", None)
        prompt_tokens = int(getattr(usage_obj, "prompt_tokens", 0) or 0) if usage_obj is not None else 0
        completion_tokens = int(getattr(usage_obj, "completion_tokens", 0) or 0) if usage_obj is not None else 0
        total_tokens = int(getattr(usage_obj, "total_tokens", 0) or 0) if usage_obj is not None else 0
        add_usage(model=model, prompt_tokens=prompt_tokens, completion_tokens=completion_tokens, total_tokens=total_tokens)

        message = response.choices[0].message
        tool_calls = getattr(message, "tool_calls", None) or []
        if tool_calls:
            tool_call = tool_calls[0]
            tool_arguments = tool_call.function.arguments or "{}"
            print(f"[SoftConstraintAgent] Tool call requested: {tool_call.function.name}")
            try:
                parsed_arguments = json.loads(tool_arguments)
            except json.JSONDecodeError:
                parsed_arguments = {}
            tool_result = evaluate_soft_constraints(
                device=parsed_arguments.get("device", payload["device"]),
                action=parsed_arguments.get("action", payload["action"]),
                context=parsed_arguments.get("context", payload["context"]),
                rules=parsed_arguments.get("rules", payload["rules"]),
            )
            tool_result["llm_tool_used"] = True
            tool_result["llm_model"] = model

            followup_messages = [
                *initial_messages,
                {
                    "role": "assistant",
                    "tool_calls": [
                        {
                            "id": tool_call.id,
                            "type": "function",
                            "function": {
                                "name": tool_call.function.name,
                                "arguments": tool_arguments,
                            },
                        }
                    ],
                },
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": json.dumps(tool_result, ensure_ascii=False),
                },
                {
                    "role": "user",
                    "content": (
                        "ツール結果を受け取りました。"
                        "ツール結果をそのまま反映した JSON オブジェクトのみを返してください。"
                    ),
                },
            ]
            final_response = client.chat.completions.create(
                model=model,
                messages=followup_messages,
                temperature=0,
            )
            final_usage_obj = getattr(final_response, "usage", None)
            add_usage(
                model=model,
                prompt_tokens=int(getattr(final_usage_obj, "prompt_tokens", 0) or 0) if final_usage_obj is not None else 0,
                completion_tokens=int(getattr(final_usage_obj, "completion_tokens", 0) or 0) if final_usage_obj is not None else 0,
                total_tokens=int(getattr(final_usage_obj, "total_tokens", 0) or 0) if final_usage_obj is not None else 0,
            )

            final_message = final_response.choices[0].message
            parsed_final = self._extract_json_object_from_message_content(getattr(final_message, "content", None))
            if parsed_final is not None:
                merged = self._merge_validated_soft_result(tool_result, parsed_final)
                merged["llm_tool_used"] = True
                merged["llm_model"] = model
                merged["llm_finalized"] = True
                print("[SoftConstraintAgent] Finalized by LLM after tool result: success")
                return merged

            print("[SoftConstraintAgent] Finalized by LLM after tool result: failed to parse, fallback to tool result")
            return tool_result

        return evaluate_soft_constraints(device=device, action=action, context=context, rules=self.soft_rules)

    def _extract_json_object_from_message_content(self, content: Any) -> Dict[str, Any] | None:
        """Extract a JSON object from assistant content text."""
        if content is None:
            return None
        if isinstance(content, str):
            text = content
        elif isinstance(content, list):
            parts: List[str] = []
            for item in content:
                if isinstance(item, dict):
                    parts.append(str(item.get("text", "")))
                else:
                    parts.append(str(getattr(item, "text", "")))
            text = "\n".join(p for p in parts if p)
        else:
            text = str(content)

        stripped = text.strip()
        if not stripped:
            return None
        try:
            parsed = json.loads(stripped)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass

        match = re.search(r"\{.*\}", stripped, re.DOTALL)
        if not match:
            return None
        try:
            parsed = json.loads(match.group(0))
        except json.JSONDecodeError:
            return None
        return parsed if isinstance(parsed, dict) else None

    def _merge_validated_soft_result(self, tool_result: Dict[str, Any], llm_result: Dict[str, Any]) -> Dict[str, Any]:
        """Merge only schema-safe fields from LLM output into soft-tool result."""
        merged = dict(tool_result)
        if not isinstance(llm_result, dict):
            return merged

        if isinstance(llm_result.get("violated"), bool):
            merged["violated"] = llm_result["violated"]
        if isinstance(llm_result.get("is_satisfied"), bool):
            merged["is_satisfied"] = llm_result["is_satisfied"]
        if isinstance(llm_result.get("reason"), str):
            merged["reason"] = llm_result["reason"]
        if isinstance(llm_result.get("violations"), list):
            merged["violations"] = llm_result["violations"]
        if isinstance(llm_result.get("improvement_opportunities"), list):
            merged["improvement_opportunities"] = llm_result["improvement_opportunities"]
        if isinstance(llm_result.get("debug_info"), dict):
            merged["debug_info"] = llm_result["debug_info"]
        if isinstance(llm_result.get("evaluation_source"), str):
            merged["evaluation_source"] = llm_result["evaluation_source"]
        if isinstance(llm_result.get("candidate_results"), list):
            merged["candidate_results"] = llm_result["candidate_results"]
        return merged

    def _soft_tool_schema(self) -> Dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": "evaluate_soft_constraints",
                "description": "Execute the deterministic soft-constraint program on a device/action/context/rules payload.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "device": {
                            "description": "Target device or command list",
                            "anyOf": [
                                {"type": "string"},
                                {"type": "array", "items": {"type": "object"}},
                            ],
                        },
                        "action": {"description": "Requested action", "type": "string"},
                        "context": {"description": "Merged environment/state context", "type": "object"},
                        "rules": {"description": "Soft constraint rules", "type": "array", "items": {"type": "object"}},
                    },
                    "required": ["device", "action", "context", "rules"],
                },
            },
        }
