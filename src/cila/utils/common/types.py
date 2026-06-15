# types.py
from __future__ import annotations
import operator
from typing import Any, Optional
#from utils.datetime_utils import _parse_time_to_minutes


# サポートする演算子
OPERATORS = {
    "==": operator.eq,
    "!=": operator.ne,
    "<": operator.lt,
    "<=": operator.le,
    ">": operator.gt,
    ">=": operator.ge
}

# ---------------- 基本的な型変換 ----------------
def _to_bool(x: Any) -> Optional[bool]:
    if isinstance(x, bool):
        return x
    if isinstance(x, (int, float)):
        return bool(x)
    if isinstance(x, str):
        s = x.strip().lower()
        if s in {"true", "yes", "on", "1"}:
            return True
        if s in {"false", "no", "off", "0"}:
            return False
    return None


def _to_number(x: Any) -> Optional[float]:
    if isinstance(x, (int, float)):
        return float(x)
    if isinstance(x, str):
        s = x.strip().replace("_", "")
        if s.isdigit():
            try:
                return float(int(s))
            except ValueError:
                return None
        try:
            return float(s)
        except ValueError:
            return None
    return None
