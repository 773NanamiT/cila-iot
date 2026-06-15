# datetime_utils.py
"""
日時関連のユーティリティ関数群
- ISO8601形式のタイムスタンプから時間値（HHMM）を抽出
- 現在の日時情報をまとめて取得
"""
import datetime
from typing import Any, Optional
from ...utils import _to_number

def extract_time_value(timestamp: str) -> int:
    """
    タイムスタンプから時間値（HHMM）を抽出する。
    """
    dt = datetime.datetime.fromisoformat(timestamp)
    return dt.hour * 100 + dt.minute

def get_current_time_info() -> dict:
    """
    現在の時刻に関する情報をまとめて返す。
    
    Returns:
        dict: {
            "now": datetime オブジェクト,
            "timestamp_str": ISO8601文字列,
            "time_value": int (HHMM)
        }
    """
    now = datetime.datetime.now()
    timestamp_str = now.isoformat()
    time_value = extract_time_value(timestamp_str)
    return {
        "now": now,
        "timestamp_str": timestamp_str,
        "time_value": time_value
    }


# ---------------- 時刻正規化 ----------------
def _looks_like_hhmm(n: int) -> bool:
    if n < 0 or n > 2359:
        return False
    hh, mm = divmod(n, 100)
    return 0 <= hh <= 23 and 0 <= mm <= 59


def _parse_time_to_minutes(v: Any) -> Optional[int]:
    # "HH:MM"
    if isinstance(v, str) and ":" in v:
        try:
            hh, mm = v.strip().split(":")
            hh, mm = int(hh), int(mm)
            if 0 <= hh <= 23 and 0 <= mm <= 59:
                return hh * 60 + mm
        except Exception:
            return None
    # 数値/数値文字列
    num = _to_number(v)
    if num is not None:
        n = int(num)
        if _looks_like_hhmm(n):           # HHMM
            return (n // 100) * 60 + (n % 100)
        if 0 <= n <= 3000:                 # 既に「分」と解釈
            return n
    return None
