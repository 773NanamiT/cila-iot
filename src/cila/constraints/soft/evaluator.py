

# evaluator.py
"""ルール評価（device/action 一致 + 条件チェック）共通ロジック（ハード制約と同一構造）"""

from typing import Any, Dict, Tuple, List
import operator

from ...utils import _norm, _coerce_with_time
from ...utils.normalization.device_normalizer import DeviceNormalizer

_DEVICE_NORMALIZER = DeviceNormalizer()


OPERATORS = {
    "==": operator.eq,
    "!=": operator.ne,
    "<": operator.lt,
    "<=" : operator.le,
    ">": operator.gt,
    ">=": operator.ge,
}

def evaluate_soft_rule(
    rule: Dict[str, Any],
    want_dev: str,
    want_act: str,
    context: Dict[str, Any],
) -> Tuple[bool, List[Dict[str, Any]], Dict[str, Any]]:
    """
    ソフト制約ルール評価:
      - device/action が一致するか
      - conditions が全て真か
    """
    
    # Normalize want_act using the same logic as rule actions
    want_act_norm = _DEVICE_NORMALIZER._map_action(want_act)

    r_dev_raw = rule.get("device")
    r_act_raw = rule.get("action")
    r_cat_raw = rule.get("category")

    r_dev = _norm(r_dev_raw) if r_dev_raw else ""
    r_cat = _norm(r_cat_raw) if r_cat_raw else ""

    try:
        if r_cat:
            r_act = _DEVICE_NORMALIZER._map_action(r_act_raw)
        elif r_dev_raw:
            r_act = _DEVICE_NORMALIZER._map_action(r_act_raw)
        else:
            r_act = _DEVICE_NORMALIZER._map_action(r_act_raw)
    except Exception:
        r_act = _norm(r_act_raw)

    rule_debug = {
        "device": r_dev,
        "action": r_act,
        "conditions": [],
    }

    device_match = False
    if r_cat:
        device_match = (r_cat == want_dev)
    elif r_dev:
        device_match = (r_dev == want_dev)
    else:
        device_match = False

    if not device_match or r_act != want_act_norm:
        rule_debug["skip_reason"] = "device/action mismatch"
        # print(f"[DEBUG][evaluate_soft_rule] skip: {rule_debug}")
        return False, [], rule_debug

    conds = rule.get("conditions", [])

    def eval_cond_list(cond_list):
        matched_conditions = []
        entries = []
        for cond in cond_list:
            var = cond.get("variable")
            op = cond.get("operator")
            rhs = cond.get("value")
            rec = {"variable": var, "operator": op, "rhs": rhs}
            if not isinstance(var, str):
                rec["result"] = "skip: variable not str"
                entries.append(rec)
                return False, [], entries
            if op not in OPERATORS:
                rec["result"] = "skip: invalid operator"
                entries.append(rec)
                return False, [], entries
            lhs = context.get(var.lower())
            if lhs is None:
                rec["lhs"] = None
                rec["result"] = "fail: lhs missing"
                entries.append(rec)
                return False, [], entries
            l_adj, r_adj, comparable = _coerce_with_time(var, lhs, rhs, op)
            rec["lhs"] = lhs
            rec["l_adj"] = l_adj
            rec["r_adj"] = r_adj
            rec["comparable"] = comparable
            if not comparable:
                rec["result"] = "fail: not comparable"
                entries.append(rec)
                return False, [], entries
            passed = OPERATORS[op](l_adj, r_adj)
            rec["passed"] = passed
            entries.append(rec)
            if not passed:
                return False, [], entries
            matched_conditions.append({"variable": var, "lhs": lhs, "operator": op, "rhs": rhs})
        return True, matched_conditions, entries

    matched_conditions = []
    rule_debug_group = []

    if isinstance(conds, dict):
        if "any_of" in conds and isinstance(conds["any_of"], list):
            any_ok = False
            for subgroup in conds["any_of"]:
                sublist = subgroup if isinstance(subgroup, list) else [subgroup]
                ok, matched, entries = eval_cond_list(sublist)
                rule_debug["conditions"].append({"any_of_branch": entries})
                if ok:
                    any_ok = True
                    matched_conditions = matched
                    break
            rule_debug["matched"] = any_ok
            # print(f"[DEBUG][evaluate_soft_rule] any_of: {rule_debug}")
            return any_ok, matched_conditions, rule_debug
        if "all_of" in conds and isinstance(conds["all_of"], list):
            flat = []
            for subgroup in conds["all_of"]:
                if isinstance(subgroup, list):
                    flat.extend(subgroup)
                else:
                    flat.append(subgroup)
            ok, matched, entries = eval_cond_list(flat)
            rule_debug["conditions"].extend(entries)
            rule_debug["matched"] = ok
            # print(f"[DEBUG][evaluate_soft_rule] all_of: {rule_debug}")
            return ok, matched, rule_debug
        rule_debug["skip_reason"] = "conditions dict with unknown keys"
        # print(f"[DEBUG][evaluate_soft_rule] skip: {rule_debug}")
        return False, [], rule_debug
    if not isinstance(conds, list):
        rule_debug["skip_reason"] = "conditions not a list or dict"
        # print(f"[DEBUG][evaluate_soft_rule] skip: {rule_debug}")
        return False, [], rule_debug
    ok, matched_conditions, entries = eval_cond_list(conds)
    rule_debug["conditions"].extend(entries)
    rule_debug["matched"] = ok
    # print(f"[DEBUG][evaluate_soft_rule] list: {rule_debug}")
    return ok, matched_conditions, rule_debug
