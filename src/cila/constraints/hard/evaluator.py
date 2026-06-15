# evaluator.py
"""ルール評価（device/action 一致 + 条件チェック）共通ロジック"""

from typing import Any, Dict, Tuple, List
import operator

from ...utils import _norm,  _coerce_with_time
from ...utils.normalization.device_normalizer import DeviceNormalizer

# device normalizer (fallback) - used when rules refer to concrete device names
_DEVICE_NORMALIZER = DeviceNormalizer()


# サポートする演算子
OPERATORS = {
    "==": operator.eq,
    "!=": operator.ne,
    "<": operator.lt,
    "<=": operator.le,
    ">": operator.gt,
    ">=": operator.ge,
}


def evaluate_rule(
    rule: Dict[str, Any],
    want_dev: str,
    want_act: str,
    context: Dict[str, Any],
) -> Tuple[bool, List[Dict[str, Any]], Dict[str, Any]]:
    """
    単一ルール評価:
      - device/action が一致するか
      - conditions が全て真か
    """
    
    # Normalize want_act using the same logic as rule actions
    # This ensures 'open' and 'on' match correctly
    want_act_norm = _DEVICE_NORMALIZER._map_action(want_act)

    # Normalize rule-side device/action/category
    r_dev_raw = rule.get("device")
    r_act_raw = rule.get("action")
    r_cat_raw = rule.get("category")

    r_dev = _norm(r_dev_raw) if r_dev_raw else ""
    r_cat = _norm(r_cat_raw) if r_cat_raw else ""

    # Normalize action token only; avoid device normalization to prevent 'unknown device' logs.
    try:
        if r_cat:
            # Rule already refers to a category; normalize only the action token
            r_act = _DEVICE_NORMALIZER._map_action(r_act_raw)
        elif r_dev_raw:
            # Rule references a concrete device name; normalize action only.
            # Device presence and matching will be handled via alias pre-check below.
            r_act = _DEVICE_NORMALIZER._map_action(r_act_raw)
        else:
            # No device or category in rule; normalize action token generically
            r_act = _DEVICE_NORMALIZER._map_action(r_act_raw)
    except Exception:
        # Fallback to simple normalization
        r_act = _norm(r_act_raw)

    rule_debug = {
        "device": r_dev,
        "action": r_act,
        "conditions": [],
    }

    # --- device / action 不一致 ---
    # Support rules that specify either a `category` or a `device` for backward compatibility.
    device_match = False
    if r_cat:
        # rule explicitly references a functional category
        device_match = (r_cat == want_dev)
    elif r_dev:
        # Rule references a concrete device name.
        # Compare normalized rule device with want_dev
        # Note: want_dev is already normalized by the caller
        device_match = (r_dev == want_dev)
    else:
        device_match = False

    if not device_match or r_act != want_act_norm:
        rule_debug["skip_reason"] = "device/action mismatch"
        return False, [], rule_debug

    conds = rule.get("conditions", [])

    def eval_cond_list(cond_list):
        """Evaluate a list of conditions as an AND group.

        Returns (ok, matched_conditions, debug_entries)
        """
        matched_conditions = []
        entries = []

        for cond in cond_list:
            var = cond.get("variable")
            op = cond.get("operator")
            rhs = cond.get("value")

            rec = {"variable": var, "operator": op, "rhs": rhs}

            # variable / operator チェック
            if not isinstance(var, str):
                rec["result"] = "skip: variable not str"
                entries.append(rec)
                return False, [], entries

            if op not in OPERATORS:
                rec["result"] = "skip: invalid operator"
                entries.append(rec)
                return False, [], entries

            # lhs の取得 (case-insensitive key)
            lhs = context.get(var.lower())
            if lhs is None:
                rec["lhs"] = None
                rec["result"] = "fail: lhs missing"
                entries.append(rec)
                return False, [], entries

            # 型/時間調整
            l_adj, r_adj, comparable = _coerce_with_time(var, lhs, rhs, op)
            rec["lhs"] = lhs
            rec["l_adj"] = l_adj
            rec["r_adj"] = r_adj
            rec["comparable"] = comparable

            if not comparable:
                rec["result"] = "fail: not comparable"
                entries.append(rec)
                return False, [], entries

            # 条件判定
            passed = OPERATORS[op](l_adj, r_adj)
            rec["passed"] = passed
            entries.append(rec)

            if not passed:
                return False, [], entries

            matched_conditions.append(
                {"variable": var, "lhs": lhs, "operator": op, "rhs": rhs}
            )

        return True, matched_conditions, entries

    # conditions can be:
    # - list => AND of conditions (backwards compatible)
    # - dict with 'any_of' => list of condition-lists; if any sub-list matches, rule matches (OR)
    # - dict with 'all_of' => equivalent to list/AND

    matched_conditions = []
    rule_debug_group = []

    # Case: dict expressing any_of/all_of
    if isinstance(conds, dict):
        if "any_of" in conds and isinstance(conds["any_of"], list):
            # OR over sub-groups
            any_ok = False
            for subgroup in conds["any_of"]:
                # subgroup can be a list of conditions or a single condition dict
                sublist = subgroup if isinstance(subgroup, list) else [subgroup]
                ok, matched, entries = eval_cond_list(sublist)
                rule_debug["conditions"].append({"any_of_branch": entries})
                if ok:
                    any_ok = True
                    matched_conditions = matched
                    break

            rule_debug["matched"] = any_ok
            return any_ok, matched_conditions, rule_debug

        if "all_of" in conds and isinstance(conds["all_of"], list):
            # Explicit AND across provided list-of-conditions (flattened)
            flat = []
            for subgroup in conds["all_of"]:
                if isinstance(subgroup, list):
                    flat.extend(subgroup)
                else:
                    flat.append(subgroup)
            ok, matched, entries = eval_cond_list(flat)
            rule_debug["conditions"].extend(entries)
            rule_debug["matched"] = ok
            return ok, matched, rule_debug

        # Unknown dict structure -> treat as invalid
        rule_debug["skip_reason"] = "conditions dict with unknown keys"
        return False, [], rule_debug

    # Default: list -> AND semantics
    if not isinstance(conds, list):
        rule_debug["skip_reason"] = "conditions not a list or dict"
        return False, [], rule_debug

    ok, matched_conditions, entries = eval_cond_list(conds)
    rule_debug["conditions"].extend(entries)
    rule_debug["matched"] = ok
    return ok, matched_conditions, rule_debug
