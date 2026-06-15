# compare_utils.py
from typing import Any, Tuple

# Import specific helpers from utils submodules to avoid circular imports
from ...utils.common import _to_bool, _to_number
from ...utils.time import _parse_time_to_minutes

_NUMERIC_OPS = {"<", "<=", ">", ">="}

# ---------------- 比較の型合わせ ----------------
def _coerce_for_compare(left: Any, right: Any, op_symbol: str) -> Tuple[Any, Any, bool]:
    if op_symbol in _NUMERIC_OPS:
        lnum = _to_number(left)
        rnum = _to_number(right)
        if lnum is not None and rnum is not None:
            return lnum, rnum, True
        return left, right, False

    lnum = _to_number(left)
    rnum = _to_number(right)
    if lnum is not None and rnum is not None:
        return lnum, rnum, True

    lbool = _to_bool(left)
    rbool = _to_bool(right)
    if lbool is not None and rbool is not None:
        return lbool, rbool, True

    return str(left), str(right), True


def _coerce_with_time(variable: str, lhs: Any, rhs: Any, op_symbol: str) -> Tuple[Any, Any, bool]:
    if variable.lower().strip() == "time" and op_symbol in _NUMERIC_OPS | {"==", "!="}:
        lmin = _parse_time_to_minutes(lhs)
        rmin = _parse_time_to_minutes(rhs)
        if lmin is not None and rmin is not None:
            return float(lmin), float(rmin), True
    return _coerce_for_compare(lhs, rhs, op_symbol)

