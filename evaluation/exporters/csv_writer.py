import os
import csv
from datetime import datetime
from pathlib import Path
import yaml

from .normalizer import _safe_json, _normalize_conflict_field, extract_pred_intent, _extract_final_proposal, extract_parsed_devices

DEFAULT_FIELDS = [
    "timestamp",
    "scenario_id",
    "user_command",
    "user_intent",
    "applicable_constraints",
    "hard_gold",
    "soft_gold",
    "cons_gold",
    "hard_pred",
    "soft_pred",
    "cons_pred",
    "intent_pred",
    "adjustment_request",
    "parsed_devices",
]


def ensure_dir(path: str):
    os.makedirs(path, exist_ok=True)


def append_run_result(out_dir: str, scenario_id: str, step_idx: int, user_command: str, env: dict, states: dict, result: dict):
    ensure_dir(out_dir)
    path = os.path.join(out_dir, "results.csv")

    # normalize detection/prediction fields
    # Use constraint_report (new format) as primary source, with fallbacks for compatibility
    constraint_report = result.get("constraint_report") or {}
    
    # Get constraint info from constraint_report first, then fallback to legacy fields
    if constraint_report:
        hard_report = constraint_report.get("hard_report", {})
        soft_report = constraint_report.get("soft_report", {})
        cons_report = constraint_report.get("cons_report", {})
        
        crit_raw = hard_report if hard_report else {}
        flex_raw = soft_report if soft_report else {}
        cons_raw = cons_report if cons_report else {}
    else:
        # Fallback to legacy field names for backward compatibility
        feval = result.get("final_evaluation") or {}
        crit_raw = (feval.get("critical_conflict") if isinstance(feval, dict) and feval.get("critical_conflict") is not None
                    else (result.get("critical_conflict") or result.get("critical_conflict_result") or {}))
        flex_raw = (feval.get("flexible_conflict") if isinstance(feval, dict) and feval.get("flexible_conflict") is not None
                    else (result.get("flexible_conflict") or result.get("flexible_conflict_result") or {}))
        cons_raw = (feval.get("consistency_result") if isinstance(feval, dict) and feval.get("consistency_result") is not None
                    else (result.get("consistency_result") or result.get("consistency") or {}))

    pred_intent_val = extract_pred_intent(result)

    # extract proposals/adjustments
    proposals = []
    araw = result.get("adjustment_requests") or result.get("adjustments") or None
    if araw is None:
        fp = result.get("final_proposal") or (result.get("final_evaluation") or {}).get("final_proposal") if isinstance(result, dict) else None
        p = _extract_final_proposal(fp)
        if p:
            proposals.append(p)
    else:
        try:
            import json
            if isinstance(araw, str):
                parsed = json.loads(araw)
                araw = parsed
        except Exception:
            pass
        if isinstance(araw, list):
            for a in araw:
                p = _extract_final_proposal(a)
                if p:
                    proposals.append(p)
        else:
            p = _extract_final_proposal(araw)
            if p:
                proposals.append(p)

    # dedupe
    seen = set()
    dedup = []
    for x in proposals:
        if x not in seen:
            seen.add(x)
            dedup.append(x)

    # load scenario metadata
    scenario_meta = {}
    try:
        base_dir = Path(__file__).resolve().parents[1]
        scen_path = base_dir / "evaluation_scenarios" / "auto_scenarios_sets" / scenario_id / "scenario.yaml"
        if scen_path.exists():
            with open(scen_path, "r", encoding="utf-8") as sf:
                scenario_meta = yaml.safe_load(sf) or {}
    except Exception:
        scenario_meta = {}

    user_intent_val = scenario_meta.get("UserIntent") or result.get("user_intent") or result.get("user_intent_in") or ""

    ac = scenario_meta.get("ApplicableConstraints") or {}
    if isinstance(ac, dict):
        applicable = {
            "Hard": ac.get("Hard") or [],
            "Soft": ac.get("Soft") or [],
            "Consistency": ac.get("Consistency") or [],
        }
    else:
        applicable = {"Hard": [], "Soft": [], "Consistency": []}

    hard_gold = soft_gold = cons_gold = False
    try:
        base_dir = Path(__file__).resolve().parents[1]
        gold_path = base_dir / "evaluation_scenarios" / "auto_scenarios_sets" / scenario_id / "gold.yaml"
        if gold_path.exists():
            with open(gold_path, "r", encoding="utf-8") as gf:
                gold = yaml.safe_load(gf) or {}
                vio = gold.get("violations") or {}
                hard_gold = bool(vio.get("hard"))
                soft_gold = bool(vio.get("soft"))
                cons_gold = bool(vio.get("consistency"))
    except Exception:
        hard_gold = soft_gold = cons_gold = False

    crit_obj = _normalize_conflict_field(crit_raw)
    # Flexible (soft) and Consistency constraints normalized conservatively to avoid false positives
    from .normalizer import _normalize_conflict_field_conservative
    flex_obj = _normalize_conflict_field_conservative(flex_raw)
    cons_obj = _normalize_conflict_field_conservative(cons_raw)

    hard_pred_val = bool(crit_obj.get("conflict"))
    soft_pred_val = bool(flex_obj.get("conflict"))
    cons_pred_val = bool(cons_obj.get("conflict"))

    intent_pred_val = pred_intent_val

    adj_request = dedup[0] if dedup else None
    if not adj_request:
        fp_val = _extract_final_proposal(result.get("final_proposal") or (result.get("final_evaluation") or {}))
        adj_request = fp_val

    # Extract device/action pairs from parsed field
    parsed_devices_str = extract_parsed_devices(result)

    row = {
        "timestamp": datetime.utcnow().isoformat(),
        "scenario_id": scenario_id,
        "user_command": user_command,
        "user_intent": user_intent_val,
        "applicable_constraints": _safe_json(applicable),
        "hard_gold": hard_gold,
        "soft_gold": soft_gold,
        "cons_gold": cons_gold,
        "hard_pred": hard_pred_val,
        "soft_pred": soft_pred_val,
        "cons_pred": cons_pred_val,
        "intent_pred": _safe_json(intent_pred_val),
        "adjustment_request": adj_request or "",
        "parsed_devices": parsed_devices_str,
    }

    write_header = not os.path.exists(path)
    with open(path, "a", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=DEFAULT_FIELDS)
        if write_header:
            writer.writeheader()
        writer.writerow(row)


__all__ = ["ensure_dir", "append_run_result", "DEFAULT_FIELDS"]
