import csv
from pathlib import Path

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
]


def read_latest_row(sdir: Path):
    path = sdir / 'results.csv'
    if not path.exists():
        return None
    with open(path, 'r', encoding='utf-8') as f:
        reader = list(csv.DictReader(f))
        if not reader:
            return None
        return reader[-1]


__all__ = ["DEFAULT_FIELDS", "read_latest_row"]
