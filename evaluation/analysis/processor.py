import json
from pathlib import Path
from typing import List

from evaluation.utils.io import load_results_csv, try_load_yaml


def _is_intent_text(s: str):
    if not isinstance(s, str):
        return False
    s = s.strip()
    if "ユーザが最終的に望んでいる意図" in s or s.startswith("ユーザが最終的に望んでいる意図"):
        return True
    if s.count("意図") >= 1 and len(s.split()) < 40:
        return True
    return False


def _extract_final_proposal_safe(item):
    if item is None:
        return None
    if isinstance(item, dict):
        if item.get("final_proposal"):
            fp = item.get("final_proposal")
            if isinstance(fp, str) and _is_intent_text(fp):
                return None
            return fp
        cmd = item.get("command")
        if isinstance(cmd, dict) and cmd.get("final_proposal"):
            fp = cmd.get("final_proposal")
            if isinstance(fp, str) and _is_intent_text(fp):
                return None
            return fp
        if item.get("command") and isinstance(item.get("command"), str):
            try:
                parsed = json.loads(item.get("command"))
                return _extract_final_proposal_safe(parsed)
            except Exception:
                return None
        ui = item.get("user_intent") or item.get("intent")
        if isinstance(ui, str) and _is_intent_text(ui):
            return None
        return None

    if isinstance(item, str):
        s = item.strip()
        try:
            parsed = json.loads(s)
            return _extract_final_proposal_safe(parsed)
        except Exception:
            if not _is_intent_text(s):
                return s
            return None

    return None


def _parse_conflict_field(val):
    if val is None:
        return False
    if isinstance(val, dict):
        if "conflict" in val:
            return bool(val.get("conflict"))
        return bool(val)
    if isinstance(val, str):
        s = val.strip()
        if not s:
            return False
        try:
            parsed = json.loads(s)
            return _parse_conflict_field(parsed)
        except Exception:
            for k in ("違反", "禁止", "ハード制約"):
                if k in s:
                    return True
            return False
    try:
        return bool(val)
    except Exception:
        return False


def summarize_pred_from_rows(rows: List[dict]) -> dict:
    pred = {
        "violations": {"hard": False, "soft": False, "consistency": False},
        "adjustment_generated": False,
        "resolved": False,
        "intent": [],
        "adjustment_requests": [],
    }

    if not rows:
        return pred

    r = rows[-1]

    try:
        pred["violations"]["hard"] = _parse_conflict_field(json.loads(r.get("critical_conflict") or "{}"))
    except Exception:
        pred["violations"]["hard"] = _parse_conflict_field(r.get("critical_conflict"))

    try:
        pred["violations"]["soft"] = _parse_conflict_field(json.loads(r.get("flexible_conflict") or "{}"))
    except Exception:
        pred["violations"]["soft"] = _parse_conflict_field(r.get("flexible_conflict"))

    try:
        pred["violations"]["consistency"] = _parse_conflict_field(
            json.loads(r.get("consistency_result") or r.get("consistency") or "{}")
        )
    except Exception:
        pred["violations"]["consistency"] = _parse_conflict_field(r.get("consistency_result") or r.get("consistency"))

    try:
        fp = json.loads(r.get("final_proposal") or "{}") if r.get("final_proposal") else {}
        if fp:
            pred["adjustment_generated"] = True
    except Exception:
        if r.get("final_proposal") and r.get("final_proposal") != "{}":
            pred["adjustment_generated"] = True

    reason = (r.get("reason") or "")
    if "全制約整合済み" in reason or "解消" in reason:
        pred["resolved"] = True

    try:
        pred_int = json.loads(r.get("pred_intent") or "[]")
        if isinstance(pred_int, list):
            pred["intent"].extend(pred_int)
        elif isinstance(pred_int, str) and pred_int:
            pred["intent"].append(pred_int)
    except Exception:
        try:
            parsed = json.loads(r.get("parsed") or "{}")
            if isinstance(parsed, dict) and parsed.get("intent"):
                if isinstance(parsed.get("intent"), list):
                    pred["intent"].extend(parsed.get("intent"))
                else:
                    pred["intent"].append(parsed.get("intent"))
        except Exception:
            pass

    try:
        adj_raw = r.get("adjustment_requests") or r.get("adjustments") or None
        proposals = []
        if adj_raw:
            try:
                adj_obj = json.loads(adj_raw)
            except Exception:
                adj_obj = adj_raw

            if isinstance(adj_obj, list):
                for a in adj_obj:
                    p = _extract_final_proposal_safe(a)
                    if p:
                        proposals.append(p)
            else:
                p = _extract_final_proposal_safe(adj_obj)
                if p:
                    proposals.append(p)

        if not proposals:
            p = _extract_final_proposal_safe(r.get("final_proposal"))
            if p:
                proposals.append(p)

        if not proposals and r.get("reason"):
            try:
                parsed_reason = json.loads(r.get("reason"))
                p = _extract_final_proposal_safe(parsed_reason)
                if p:
                    proposals.append(p)
            except Exception:
                try:
                    rr = r.get("reason")
                    import codecs
                    rr2 = codecs.decode(rr, 'unicode_escape')
                    parsed_reason = json.loads(rr2)
                    p = _extract_final_proposal_safe(parsed_reason)
                    if p:
                        proposals.append(p)
                except Exception:
                    pass

        if proposals:
            seen = set()
            dedup = []
            for x in proposals:
                if x not in seen:
                    seen.add(x)
                    dedup.append(x)
            pred["adjustment_requests"] = dedup
    except Exception:
        fp = r.get("final_proposal")
        if fp and fp != "{}":
            try:
                parsed = json.loads(fp)
                p = _extract_final_proposal_safe(parsed)
                if p:
                    pred["adjustment_requests"] = [p]
            except Exception:
                if isinstance(fp, str) and not _is_intent_text(fp):
                    pred["adjustment_requests"] = [fp]

    pred["intent"] = list(dict.fromkeys(pred["intent"]))
    return pred


def build_gt_from_scenario_dir(sdir: Path):
    for name in ("gold.yaml", "gold_labels.yaml"):
        p = Path(__file__).resolve().parents[1] / "evaluation_scenarios" / sdir.name / name
        if p.exists():
            return try_load_yaml(p)
    return None


__all__ = ["summarize_pred_from_rows", "build_gt_from_scenario_dir"]
