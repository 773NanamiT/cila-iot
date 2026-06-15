# parser.py
from __future__ import annotations

import json
import re


NO_CONFLICT_TYPES = ["該当なし", "none", "None", ""]


def _normalize_conflict_type(raw_type: str) -> str:
    text = str(raw_type or "").strip()
    lower = text.lower()
    if text in ["なし", "無し"] or lower in ["none", "n/a", "na", ""]:
        return "該当なし"
    if text in ["C1", "C2", "C3", "該当なし"]:
        return text
    return text


def _text_indicates_conflict(text: str) -> bool:
    if not text:
        return False

    normalized = str(text).replace(" ", "")
    no_violation_markers = [
        "違反しない",
        "違反はない",
        "問題ない",
        "問題はない",
        "抵触しない",
        "矛盾しない",
        "競合しない",
        "衝突しない",
        "不整合はない",
        "不整合もない",
        "不整合も見られない",
        "競合は見られない",
        "矛盾は見られない",
        "整合している",
        "整合性が保たれている",
        "競合は存在しない",
        "整合性制約に違反する要素はない",
    ]

    if any(marker in normalized for marker in no_violation_markers):
        return False

    if "違反" in normalized:
        return True

    positive_markers = ["矛盾", "競合", "衝突", "不整合", "抵触", "両立しない"]
    false_positive_markers = ["矛盾しない", "競合しない", "衝突しない"]
    if any(marker in normalized for marker in false_positive_markers):
        return False
    return any(marker in normalized for marker in positive_markers)


def _derive_conflict(result_type: str, reasoning: str, explicit_conflict: bool | None) -> bool:
    type_based = result_type not in NO_CONFLICT_TYPES
    text_based = _text_indicates_conflict(reasoning)

    # Prefer explicit conflict flag when available from model JSON.
    if explicit_conflict is not None:
        return explicit_conflict

    # Conservative fallback for non-JSON / partial outputs:
    # if type says "no conflict", keep it as no conflict even if wording contains
    # conflict-related nouns in negated expressions.
    if not type_based:
        return False

    # For conflict types, allow text evidence as supporting signal.
    if text_based:
        return True

    # Type itself indicates conflict.
    return True


def _validate_consistency_result(result: dict) -> tuple[bool, str]:
    """
    ConsistencyConstraintのLLM出力をバリデーション
    
    Note:
      - 完全なJSON必須ではなく、パーサが処理可能な形式を許容
      - `type` フィールドは必須
      - `reasoning` または `reason` いずれかが必須
      - `chain_of_thought` は不完全でも OK（パーサで step5_synthesis を抽出可能）
    
    Args:
        result: LLMから返された整合性検証結果
        
    Returns:
        (is_valid, error_message)
    """
    # typeの検証（任意）
    result_type = result.get("type", "")
    if not isinstance(result_type, str):
        return False, f"'type' must be string, got {type(result_type).__name__}"
    
    # conflictフィールドの検証（存在すれば型検証）
    if "conflict" in result:
        conflict_value = result.get("conflict")
        if not isinstance(conflict_value, bool):
            return False, f"'conflict' must be boolean, got {type(conflict_value).__name__}"
    
    # chain_of_thoughtの検証（完全でなくてもOK、パーサが処理可能）
    if "chain_of_thought" in result:
        cot = result["chain_of_thought"]
        if not isinstance(cot, dict):
            return False, "'chain_of_thought' must be a dictionary if present"
        # 完全性チェックは不要：不完全なCoTからでも step5_synthesis を正規表現で抽出可能
    
    # reasoningまたはreasonフィールドのいずれかが必須
    if not result.get("reasoning") and not result.get("reason"):
        return False, "Missing 'reasoning' or 'reason' field"
    
    return True, ""


def parse_conflict_type_response(reply: str):
    """
    LLM応答をパースし、バリデーションを適用する
    JSONフォーマットとレガシーフォーマットの両方をサポート
    
    Returns:
        dict: 詳細版（full）と簡潔版（summary）を含む辞書
              {
                "full": { "type", "reasoning", "chain_of_thought", ... },
                "summary": { "type", "step5_synthesis" }  # ターミナル表示用
              }
    """
    # まずJSONフォーマットを試みる
    json_match = re.search(r'\{.*\}', reply, re.DOTALL)
    if json_match:
        try:
            result = json.loads(json_match.group())

            result["type"] = _normalize_conflict_type(result.get("type", ""))
            t = result.get("type", "")
            explicit_conflict = result.get("conflict") if "conflict" in result else None
            reasoning_text = result.get("reasoning") or result.get("reason") or ""
            result["conflict"] = _derive_conflict(t, reasoning_text, explicit_conflict)

            # バリデーション
            is_valid, error_msg = _validate_consistency_result(result)
            if not is_valid:
                print(f"[ConsistencyParser] Validation failed: {error_msg}")
                print(f"[ConsistencyParser] Returning safe default")
                default = {
                    "type": "該当なし",
                    "conflict": False,
                    "reasoning": f"Validation error: {error_msg}",
                    "reason": f"Validation error: {error_msg}"
                }
                return {
                    "full": default,
                    "summary": {
                        "type": default["type"],
                        "step5_synthesis": default["reasoning"]
                    }
                }

            # 後方互換性のためにreasonフィールドも追加
            if "reasoning" in result and "reason" not in result:
                result["reason"] = result["reasoning"]
            elif "reason" in result and "reasoning" not in result:
                result["reasoning"] = result["reason"]

            # 簡潔版を作成（step5_synthesisのみ）
            summary = {
                "type": result.get("type", "該当なし"),
                "step5_synthesis": result.get("chain_of_thought", {}).get("step5_synthesis", "")
            }

            return {
                "full": result,
                "summary": summary
            }
        except json.JSONDecodeError:
            # JSONパース失敗、レガシーフォーマットにフォールバック
            pass
    
    # レガシーフォーマットのパース
    conflict_type = ""
    reason = ""
    step5_synthesis = ""

    # 不完全なJSONからでも step5_synthesis を抽出してみる
    step5_match = re.search(r'"step5_synthesis"\s*:\s*"([^"]*)"', reply)
    if step5_match:
        step5_synthesis = step5_match.group(1)

    # type フィールドを抽出
    type_match = re.search(r'"type"\s*:\s*"([^"]*)"', reply)
    if type_match:
        conflict_type = type_match.group(1)

    for line in reply.splitlines():
        # Accept legacy list/bullet formats like:
        # "- 競合タイプ: ...", "・競合タイプ：..."
        line_stripped = line.strip()
        line_norm = re.sub(r"^\s*[-*・]\s*", "", line_stripped)

        m_type = re.match(r"^競合タイプ\s*[:：]\s*(.+)$", line_norm)
        if m_type:
            conflict_type = m_type.group(1).strip()
            continue

        m_reason = re.match(r"^理由\s*[:：]\s*(.+)$", line_norm)
        if m_reason:
            reason = m_reason.group(1).strip()

    if not conflict_type:
        conflict_type = "該当なし"
    conflict_type = _normalize_conflict_type(conflict_type)
    
    if not reason:
        reason = step5_synthesis if step5_synthesis else reply

    result = {
        "type": conflict_type,
        "reason": reason,
        "reasoning": reason,
        "conflict": _derive_conflict(conflict_type, reason, None),
    }
    
    # レガシーフォーマットでも基本的なバリデーションを適用
    is_valid, error_msg = _validate_consistency_result(result)
    if not is_valid:
        print(f"[ConsistencyParser] Legacy format validation failed: {error_msg}")
        result["conflict"] = False
        result["type"] = "該当なし"
    
    # 簡潔版を作成
    summary = {
        "type": result.get("type", "該当なし"),
        "step5_synthesis": step5_synthesis if step5_synthesis else result.get("reasoning", "")
    }

    return {
        "full": result,
        "summary": summary
    }
