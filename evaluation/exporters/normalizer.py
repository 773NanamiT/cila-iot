import json


def extract_parsed_devices(result):
    """Extract device/action pairs from the parsed field in the result.
    
    Returns a semicolon-separated string of device/action pairs,
    e.g., "speaker/on" or "window/open;aircon/on"
    """
    if not isinstance(result, dict):
        return ""
    
    parsed = result.get("parsed")
    if not parsed:
        return ""
    
    devices = []
    
    # Handle list of parsed items (most common case)
    if isinstance(parsed, list):
        for item in parsed:
            if isinstance(item, dict):
                device = item.get("device") or item.get("device_name")
                action = item.get("action") or item.get("action_name")
                if device and action:
                    devices.append(f"{device}/{action}")
    # Handle dict structure
    elif isinstance(parsed, dict):
        # Check for targets field (list of devices)
        targets = parsed.get("targets")
        if isinstance(targets, list):
            for target in targets:
                if isinstance(target, dict):
                    device = target.get("device") or target.get("device_name")
                    action = target.get("action") or target.get("action_name")
                    if device and action:
                        devices.append(f"{device}/{action}")
        else:
            # Single device/action pair
            device = parsed.get("device") or parsed.get("device_name")
            action = parsed.get("action") or parsed.get("action_name")
            if device and action:
                devices.append(f"{device}/{action}")
    
    return ";".join(devices)


def _safe_json(obj):
    try:
        if isinstance(obj, str):
            s = obj.strip()
            cur = s
            import codecs
            for _ in range(6):
                if (cur.startswith('{') and cur.endswith('}')) or (cur.startswith('[') and cur.endswith(']')):
                    try:
                        parsed = json.loads(cur)
                        return json.dumps(parsed, ensure_ascii=False)
                    except Exception:
                        pass
                try:
                    dec = codecs.decode(cur, 'unicode_escape')
                    if dec == cur:
                        if cur.startswith('"') and cur.endswith('"'):
                            cur = cur[1:-1]
                        else:
                            break
                    else:
                        cur = dec
                except Exception:
                    nxt = cur.replace('\\"', '"').replace('""', '"').replace('\\\\', '\\')
                    if nxt == cur:
                        break
                    cur = nxt
            return json.dumps(s, ensure_ascii=False)
        return json.dumps(obj, ensure_ascii=False)
    except Exception:
        return json.dumps(str(obj), ensure_ascii=False)


def _normalize_conflict_field(val):
    if val is None:
        return {}
    if isinstance(val, dict):
        # Check for 'conflict' key first
        if 'conflict' in val:
            return val
        # Check for 'violations' key (used in constraint reports)
        if 'violations' in val:
            violations = val.get('violations') or []
            return {'conflict': bool(violations), 'reason': violations if violations else ''}
        # Check for 'type' field
        if 'type' in val:
            t = val.get('type') or ''
            if isinstance(t, str) and t.strip() in ('該当なし', 'none', 'None', ''):
                return {'conflict': False, 'reason': val.get('reason', '')}
            return {'conflict': True, 'reason': val}
        # If dict is empty, treat as no conflict
        if not val:
            return {'conflict': False, 'reason': ''}
        # Otherwise, treat as conflict
        return {'conflict': True, 'reason': val}
    if isinstance(val, bool):
        return {'conflict': bool(val), 'reason': ''}
    if isinstance(val, (list, tuple)):
        return {'conflict': bool(val), 'reason': val}
    if isinstance(val, str):
        s = val.strip()
        if not s:
            return {}
        try:
            parsed = json.loads(s)
            if isinstance(parsed, dict):
                if 'conflict' in parsed:
                    return parsed
                return {'conflict': True, 'reason': parsed}
            if isinstance(parsed, bool):
                return {'conflict': bool(parsed), 'reason': ''}
            return {'conflict': True, 'reason': parsed}
        except Exception:
            keywords = ['違反', '禁止', 'ハード制約']
            for k in keywords:
                if k in s:
                    return {'conflict': True, 'reason': s}
            return {}
    return {}

def _normalize_conflict_field_conservative(val):
    """Conservative normalization: only mark conflict True with explicit signals.

    Used for flexible (soft) constraints to avoid false positives.
    """
    if val is None:
        return {}
    if isinstance(val, bool):
        return {'conflict': bool(val), 'reason': ''}
    if isinstance(val, dict):
        if 'conflict' in val:
            return {'conflict': bool(val.get('conflict')), 'reason': val.get('reason', '')}
        # Check for improvement_opportunities (soft constraints)
        if 'improvement_opportunities' in val:
            items = val.get('improvement_opportunities') or []
            return {'conflict': bool(items), 'reason': val.get('reason', '')}
        # Check for inconsistencies (consistency constraints)
        if 'inconsistencies' in val:
            items = val.get('inconsistencies') or []
            return {'conflict': bool(items), 'reason': val.get('reason', '')}
        # Check for generic violations/conflicts fields
        for key in ('violations', 'conflicts'):
            if key in val:
                items = val.get(key) or []
                return {'conflict': bool(items), 'reason': val.get('reason', '')}
        t = (val.get('type') or '').strip() if 'type' in val else ''
        if t in ('該当なし', 'none', 'None', 'no_conflict', ''):
            return {'conflict': False, 'reason': val.get('reason', '')}
        if not val:
            return {'conflict': False, 'reason': ''}
        return {'conflict': False, 'reason': val}
    if isinstance(val, (list, tuple)):
        return {'conflict': bool(val), 'reason': val}
    if isinstance(val, str):
        s = val.strip()
        if not s:
            return {}
        try:
            parsed = json.loads(s)
            if isinstance(parsed, dict):
                if 'conflict' in parsed:
                    return {'conflict': bool(parsed.get('conflict')), 'reason': parsed.get('reason', '')}
                for key in ('violations', 'conflicts'):
                    if key in parsed:
                        items = parsed.get(key) or []
                        return {'conflict': bool(items), 'reason': parsed.get('reason', '')}
                t = (parsed.get('type') or '').strip() if isinstance(parsed, dict) else ''
                if t in ('該当なし', 'none', 'None', 'no_conflict', ''):
                    return {'conflict': False, 'reason': parsed.get('reason', '')}
                return {'conflict': False, 'reason': parsed}
            if isinstance(parsed, bool):
                return {'conflict': bool(parsed), 'reason': ''}
            return {'conflict': False, 'reason': parsed}
        except Exception:
            keywords = ['違反', '禁止', 'ハード制約']
            for k in keywords:
                if k in s:
                    return {'conflict': True, 'reason': s}
            return {}
    return {}


def extract_pred_intent(result):
    """Return list of predicted intent strings from result structure."""
    feval = result.get("final_evaluation") or {}
    feval_ui = None
    if isinstance(feval, dict):
        feval_ui = feval.get("user_intent") or feval.get("intent")

    pred_intent_raw = None
    if isinstance(feval_ui, dict) and feval_ui.get("intent") is not None:
        pred_intent_raw = feval_ui.get("intent")
    elif feval_ui is not None:
        pred_intent_raw = feval_ui
    else:
        pred_intent_raw = result.get("pred_intent") if "pred_intent" in result else (result.get("intent") or [])

    if isinstance(pred_intent_raw, str):
        if "," in pred_intent_raw:
            pred_intent_val = [p.strip() for p in pred_intent_raw.split(",") if p.strip()]
        else:
            pred_intent_val = [pred_intent_raw] if pred_intent_raw.strip() else []
    elif isinstance(pred_intent_raw, dict):
        pred_intent_val = [pred_intent_raw.get('intent')] if pred_intent_raw.get('intent') else []
    else:
        try:
            pred_intent_val = list(pred_intent_raw) if pred_intent_raw else []
        except Exception:
            pred_intent_val = []

    clean_pred_vals = []
    for item in pred_intent_val:
        if isinstance(item, str):
            v = item.strip()
            if v.startswith('"') and v.endswith('"'):
                v = v[1:-1]
            v = v.replace('\\"', '"')
            v = v.replace('""', '"')
            v = v.strip()
            if v:
                clean_pred_vals.append(v)
        else:
            clean_pred_vals.append(item)
    return clean_pred_vals


def _extract_final_proposal(item):
    if item is None:
        return None
    if isinstance(item, dict):
        if item.get("final_proposal"):
            return item.get("final_proposal")
        cmd = item.get("command")
        if isinstance(cmd, dict) and cmd.get("final_proposal"):
            return cmd.get("final_proposal")
        if isinstance(item.get("command"), str):
            try:
                parsed = json.loads(item.get("command"))
                return _extract_final_proposal(parsed)
            except Exception:
                return None
        return None
    if isinstance(item, str):
        s = item.strip()
        try:
            parsed = json.loads(s)
            return _extract_final_proposal(parsed)
        except Exception:
            return s if s else None
    return None


__all__ = [
    "_safe_json",
    "_normalize_conflict_field",
    "extract_pred_intent",
    "_extract_final_proposal",
    "extract_parsed_devices",
]
