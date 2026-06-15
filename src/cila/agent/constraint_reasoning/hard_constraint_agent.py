"""
Round 2: HardConstraintAgent

ハード制約の評価：安全、禁止、法的/物理的に不可な操作の検出。
LLM が外部ツール constraints.hard.tool を呼び出して判定する。
"""

from __future__ import annotations

import json
import os
import re
import time
from typing import Dict, Any, List

from ..blackboard import Blackboard, HardReportMsg, TaskSpecMsg
from ...constraints.hard.tool import evaluate_hard_constraints
from ...utils.llm_usage_tracker import add_usage

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OpenAI = None
    OPENAI_AVAILABLE = False


class HardConstraintAgent:
    """
    ハード制約の評価：安全、禁止、法的/物理的に不可な操作の検出。
    外部の constraints.hard ツール から評価ロジックを呼び出す。
    """

    def __init__(self, name: str = "HardConstraintAgent", multi_device_mode: str = "first_only"):
        self.name = name
        # 制約ルール（context から取得することも可能）
        self.hard_rules: List[Dict[str, Any]] = []
        # 複数デバイス処理モード: "first_only", "sequential", "parallel"
        self.multi_device_mode = multi_device_mode

    def evaluate(self, blackboard: Blackboard, trace_id: str, task_spec: TaskSpecMsg) -> HardReportMsg:
        """
        ハード制約を評価。
        外部ツール constraints.hard.tool を利用した評価。

        Args:
            blackboard: Blackboard インスタンス
            trace_id: トレースID
            task_spec: TaskSpecMsg

        Returns:
            HardReportMsg
        """
        start_time = time.time()
        commands = self._get_all_commands(task_spec)
        has_multi_commands = len(commands) > 1

        if self.multi_device_mode == "first_only" and has_multi_commands:
            print(
                f"[HardConstraintAgent] Detected {len(commands)} commands while mode=first_only. "
                "Auto-switching to sequential evaluation."
            )
            return self._evaluate_sequential(blackboard, trace_id, task_spec, start_time)

        # 複数デバイス処理モードに応じて評価
        if self.multi_device_mode == "sequential":
            return self._evaluate_sequential(blackboard, trace_id, task_spec, start_time)
        elif self.multi_device_mode == "parallel":
            return self._evaluate_parallel(blackboard, trace_id, task_spec, start_time)
        else:
            # デフォルト: 最初のデバイスのみ評価（従来の動作）
            return self._evaluate_first_only(blackboard, trace_id, task_spec, start_time)

    def _evaluate_first_only(self, blackboard: Blackboard, trace_id: str, task_spec: TaskSpecMsg, start_time: float) -> HardReportMsg:
        """最初のデバイスのみを評価（従来の動作）"""
        violations = []
        is_feasible = True
        severity_scores = {}

        want_dev = self._extract_device(task_spec)
        want_act = self._extract_action(task_spec)
        context = self._build_context(task_spec)

        evaluation = self._evaluate_hard_tool(want_dev, want_act, context)
        violations = list(evaluation.get("violations", []))
        # 1つでも違反があれば is_feasible = False に統一
        is_feasible = len(violations) == 0
        severity_scores = dict(evaluation.get("severity_scores", {}))

        msg = HardReportMsg(
            trace_id=trace_id,
            producer=self.name,
            round=2,
            violations=violations,
            is_feasible=is_feasible,
            severity_scores=severity_scores,
        )

        blackboard.publish(msg)

        # トレース記録
        duration_ms = (time.time() - start_time) * 1000
        blackboard.log_agent_execution(
            self.name,
            2,
            {
                "violations": len(violations),
                "is_feasible": is_feasible,
                "tool": evaluation.get("evaluation_source", "constraints.hard.tool"),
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
            text = (cmd.get("text") or "").lower()
            if "カメラ" in text or "camera" in text:
                return "camera"
            if "マイク" in text or "micro" in text:
                return "microphone"
            if "ドア" in text or "door" in text:
                return "door_lock"
            if "窓" in text or "window" in text:
                return "window"
        return "unknown"

    def _extract_action(self, task_spec: TaskSpecMsg) -> str:
        """TaskSpec から action を抽出（ヒューリスティック対応）"""
        if task_spec.parsed_commands and task_spec.parsed_commands.commands:
            cmd = task_spec.parsed_commands.commands[0]
            act = cmd.get("action")
            if act:
                return act
            text = (cmd.get("text") or "").lower()
            
            # デバイス固有のアクション推論
            device = self._extract_device(task_spec)
            
            # カメラ関連：「見せて」「確認」「映して」などはonとして扱う
            if device == "camera":
                if any(tok in text for tok in ["見せ", "確認", "映", "撮", "チェック", "show", "view", "see"]):
                    return "on"
            
            # 一般的なアクションパターン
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

    def set_hard_rules(self, rules: List[Dict[str, Any]]) -> None:
        """ハード制約ルールを設定"""
        self.hard_rules = rules

    def _evaluate_sequential(self, blackboard: Blackboard, trace_id: str, task_spec: TaskSpecMsg, start_time: float) -> HardReportMsg:
        """Option 1: 複数デバイスを逐次的に評価"""
        all_violations = []
        all_severity_scores = {}
        is_feasible = True
        
        # 全てのデバイスコマンドを取得
        commands = self._get_all_commands(task_spec)
        
        # デバイスが1つの場合は first_only と同じ動作
        if len(commands) <= 1:
            return self._evaluate_first_only(blackboard, trace_id, task_spec, start_time)
        
        print(f"\n[HardConstraintAgent] Sequential mode: Evaluating {len(commands)} devices")
        
        for idx, cmd in enumerate(commands):
            device = cmd.get("device", "unknown")
            action = cmd.get("action", "unknown")
            
            print(f"  [{idx+1}/{len(commands)}] Evaluating: {device} → {action}")
            
            evaluation = self._evaluate_hard_tool(device, action, self._build_context(task_spec))
            violations = evaluation.get("violations", [])

            if violations:
                all_violations.extend(violations)
                is_feasible = False
                for rule_id, score in (evaluation.get("severity_scores", {}) or {}).items():
                    all_severity_scores[f"{rule_id}_{device}"] = score
        
        msg = HardReportMsg(
            trace_id=trace_id,
            producer=self.name,
            round=2,
            violations=all_violations,
            is_feasible=is_feasible,
            severity_scores=all_severity_scores,
        )
        
        blackboard.publish(msg)
        
        duration_ms = (time.time() - start_time) * 1000
        blackboard.log_agent_execution(
            self.name,
            2,
            {
                "mode": "sequential",
                "devices_evaluated": len(commands),
                "violations": len(all_violations),
                "is_feasible": is_feasible,
            },
            duration_ms,
        )
        
        return msg

    def _evaluate_parallel(self, blackboard: Blackboard, trace_id: str, task_spec: TaskSpecMsg, start_time: float) -> HardReportMsg:
        """Option 2: 複数デバイスを並列評価"""
        all_violations = []
        all_severity_scores = {}
        is_feasible = True
        
        # 全てのデバイスコマンドを取得
        commands = self._get_all_commands(task_spec)
        
        # デバイスが1つの場合は first_only と同じ動作
        if len(commands) <= 1:
            return self._evaluate_first_only(blackboard, trace_id, task_spec, start_time)
        
        print(f"\n[HardConstraintAgent] Parallel mode: Evaluating {len(commands)} devices")
        
        # 1. 各デバイスを並列的に評価（実装上は逐次だが、相互作用を考慮）
        for idx, cmd in enumerate(commands):
            device = cmd.get("device", "unknown")
            action = cmd.get("action", "unknown")
            
            print(f"  [{idx+1}/{len(commands)}] Evaluating: {device} → {action}")
            
            evaluation = self._evaluate_hard_tool(device, action, self._build_context(task_spec))
            violations = evaluation.get("violations", [])
            
            if violations:
                all_violations.extend(violations)
                is_feasible = False
                for rule_id, score in (evaluation.get("severity_scores", {}) or {}).items():
                    all_severity_scores[f"{rule_id}_{device}"] = score
        
        msg = HardReportMsg(
            trace_id=trace_id,
            producer=self.name,
            round=2,
            violations=all_violations,
            is_feasible=is_feasible,
            severity_scores=all_severity_scores,
        )
        
        blackboard.publish(msg)
        
        duration_ms = (time.time() - start_time) * 1000
        blackboard.log_agent_execution(
            self.name,
            2,
            {
                "mode": "parallel",
                "devices_evaluated": len(commands),
                "violations": len(all_violations),
                "is_feasible": is_feasible,
            },
            duration_ms,
        )
        
        return msg

    def _get_all_commands(self, task_spec: TaskSpecMsg) -> List[Dict[str, Any]]:
        """TaskSpecから全てのコマンドを取得"""
        if task_spec.parsed_commands and task_spec.parsed_commands.commands:
            return task_spec.parsed_commands.commands
        return []

    def _evaluate_hard_tool(self, device: Any, action: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Hard constraint tool path with LLM orchestration and safe fallback."""
        mode = os.getenv("CILA_HARD_AGENT_MODE", "tool").lower()

        if mode in {"zero_shot", "llm_direct", "direct_llm"}:
            try:
                print("[HardConstraintAgent] Path: LLM zero-shot direct inference")
                return self._invoke_llm_direct(device, action, context)
            except Exception as error:
                print(f"[HardConstraintAgent] LLM direct path failed, falling back to direct tool execution: {error}")

        if self._should_use_llm_tool():
            try:
                model = os.getenv("CILA_HARD_LLM_MODEL", "gpt-4.1-nano")
                print(f"[HardConstraintAgent] Path: LLM agent tool-calling -> evaluate_hard_constraints (model={model})")
                result = self._invoke_llm_tool(device, action, context)
                if result.get("llm_tool_used"):
                    print("[HardConstraintAgent] Result: LLM agent invoked external hard-constraint tool")
                return result
            except Exception as error:
                print(f"[HardConstraintAgent] LLM tool path failed, falling back to direct tool execution: {error}")

        print("[HardConstraintAgent] Path: Direct tool execution -> evaluate_hard_constraints")
        return evaluate_hard_constraints(device=device, action=action, context=context, rules=self.hard_rules)

    def _invoke_llm_direct(self, device: Any, action: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Run hard-constraint decision via direct zero-shot LLM backend (no tool-calling)."""
        from evaluation.cli.ablation.hard_llm_client import detect_hard_via_llm

        env_state = context.get("env") if isinstance(context.get("env"), dict) else context
        state_map = context.get("state") if isinstance(context.get("state"), dict) else context
        llm_result = detect_hard_via_llm(device, action, env_state, state_map, self.hard_rules)
        conflict = bool(llm_result.get("conflict", False))
        reason = str(llm_result.get("reason", ""))

        violations: List[Dict[str, Any]] = []
        severity_scores: Dict[str, float] = {}
        if conflict:
            violations.append(
                {
                    "type": "hard",
                    "rule": "LLM_DIRECT",
                    "description": reason or "Hard constraint violation detected by LLM direct inference",
                    "device": str(device),
                    "action": action,
                }
            )
            severity_scores["LLM_DIRECT"] = 1.0

        return {
            "conflict": conflict,
            "is_feasible": not conflict,
            "reason": reason,
            "matched_rule": None,
            "matched_conditions": [],
            "violations": violations,
            "severity_scores": severity_scores,
            "debug_info": {"mode": "llm_direct_zero_shot"},
            "evaluation_source": "llm_direct_zero_shot",
            "llm_tool_used": False,
        }

    def _should_use_llm_tool(self) -> bool:
        mode = os.getenv("CILA_HARD_AGENT_MODE", "tool").lower()
        if mode in {"direct", "src"}:
            return False
        if not OPENAI_AVAILABLE:
            return False
        if not os.getenv("OPENAI_API_KEY"):
            return False
        return True

    def _invoke_llm_tool(self, device: Any, action: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Ask the LLM to call the hard tool, then let the LLM return final JSON from tool output."""
        if OpenAI is None:
            raise RuntimeError("openai package is not available")

        client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        model = os.getenv("CILA_HARD_LLM_MODEL", "gpt-4.1-nano")
        payload = {
            "device": device,
            "action": action,
            "context": context,
            "rules": self.hard_rules,
        }

        initial_messages = [
            {
                "role": "system",
                "content": (
                    "あなたはスマートホームのハード制約判定エージェントです。"
                    " 必ず外部ツール evaluate_hard_constraints を呼び出し、"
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
            tools=[self._hard_tool_schema()],
            tool_choice={"type": "function", "function": {"name": "evaluate_hard_constraints"}},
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
            print(f"[HardConstraintAgent] Tool call requested: {tool_call.function.name}")
            try:
                parsed_arguments = json.loads(tool_arguments)
            except json.JSONDecodeError:
                parsed_arguments = {}
            tool_result = evaluate_hard_constraints(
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
                merged = self._merge_validated_hard_result(tool_result, parsed_final)
                merged["llm_tool_used"] = True
                merged["llm_model"] = model
                merged["llm_finalized"] = True
                print("[HardConstraintAgent] Finalized by LLM after tool result: success")
                return merged

            print("[HardConstraintAgent] Finalized by LLM after tool result: failed to parse, fallback to tool result")
            return tool_result

        return evaluate_hard_constraints(device=device, action=action, context=context, rules=self.hard_rules)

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

    def _merge_validated_hard_result(self, tool_result: Dict[str, Any], llm_result: Dict[str, Any]) -> Dict[str, Any]:
        """Merge only schema-safe fields from LLM output into hard-tool result."""
        merged = dict(tool_result)
        if not isinstance(llm_result, dict):
            return merged

        if isinstance(llm_result.get("conflict"), bool):
            merged["conflict"] = llm_result["conflict"]
        if isinstance(llm_result.get("is_feasible"), bool):
            merged["is_feasible"] = llm_result["is_feasible"]
        if isinstance(llm_result.get("reason"), str):
            merged["reason"] = llm_result["reason"]

        matched_rule = llm_result.get("matched_rule")
        if isinstance(matched_rule, dict) or matched_rule is None:
            merged["matched_rule"] = matched_rule
        if isinstance(llm_result.get("matched_conditions"), list):
            merged["matched_conditions"] = llm_result["matched_conditions"]
        if isinstance(llm_result.get("violations"), list):
            merged["violations"] = llm_result["violations"]

        severity_scores = llm_result.get("severity_scores")
        if isinstance(severity_scores, dict):
            cleaned_scores: Dict[str, float] = {}
            for key, value in severity_scores.items():
                if isinstance(key, str) and isinstance(value, (int, float)) and not isinstance(value, bool):
                    cleaned_scores[key] = float(value)
            merged["severity_scores"] = cleaned_scores

        if isinstance(llm_result.get("debug_info"), dict):
            merged["debug_info"] = llm_result["debug_info"]
        if isinstance(llm_result.get("evaluation_source"), str):
            merged["evaluation_source"] = llm_result["evaluation_source"]
        if isinstance(llm_result.get("candidate_results"), list):
            merged["candidate_results"] = llm_result["candidate_results"]
        return merged

    def _hard_tool_schema(self) -> Dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": "evaluate_hard_constraints",
                "description": "Execute the deterministic hard-constraint program on a device/action/context/rules payload.",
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
                        "rules": {"description": "Hard constraint rules", "type": "array", "items": {"type": "object"}},
                    },
                    "required": ["device", "action", "context", "rules"],
                },
            },
        }
