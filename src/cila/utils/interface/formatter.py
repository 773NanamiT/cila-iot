# formatter.py
from typing import Any, Dict

def format_dict_for_prompt(title, data_dict):
    if not data_dict:
        return f"{title}: 情報がありません。"
    return f"{title}:\n" + "\n".join(
        [f"- {k.replace('_', ' ').capitalize()}: {v}" for k, v in data_dict.items()]
    )

# ---------------- ユーティリティ ----------------
def _normalize_keys_lower(d: Dict[str, Any]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for k, v in (d or {}).items():
        out[str(k).lower()] = v
    return out


def _norm(s: Any) -> str:
    return "" if s is None else str(s).strip().lower()

def build_context(env, state):
    ctx_env = _normalize_keys_lower(env)
    ctx_state = _normalize_keys_lower(state)
    return {**ctx_env, **ctx_state}

def normalize_device_action(device, action):
    # keep backward-compatible API: normalize to canonical category + action token
    from ...utils.normalization.device_normalizer import DeviceNormalizer
    try:
        normalizer = DeviceNormalizer()
        return normalizer.normalize(device, action)
    except Exception:
        return _norm(device), _norm(action)

def init_debug_info(want_dev, want_act):
    return {
        "searched_device": want_dev,
        "searched_action": want_act,
        "candidate_rules": [],
    }
