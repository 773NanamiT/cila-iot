import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple


def _as_bool(v) -> bool:
    if v is None:
        return False
    if isinstance(v, bool):
        return v
    s = str(v).strip().lower()
    if s in ("true", "t", "1", "yes", "y"):
        return True
    if s in ("false", "f", "0", "no", "n", ""):
        return False
    return bool(s)


def safe_div(a: float, b: float) -> float:
    try:
        return a / b if b else 0.0
    except Exception:
        return 0.0


def compute_binary_metrics(golds: List[bool], preds: List[bool], prefix: str) -> Dict[str, float]:
    tp = fp = fn = tn = 0
    for g, p in zip(golds, preds):
        if g and p:
            tp += 1
        elif (not g) and p:
            fp += 1
        elif g and (not p):
            fn += 1
        else:
            tn += 1
    precision = safe_div(tp, tp + fp)
    recall = safe_div(tp, tp + fn)
    f1 = safe_div(2 * precision * recall, (precision + recall)) if (precision + recall) else 0.0
    out = {
        f"{prefix}_tp": tp,
        f"{prefix}_fp": fp,
        f"{prefix}_fn": fn,
        f"{prefix}_tn": tn,
        f"{prefix}_precision": round(precision, 6),
        f"{prefix}_recall": round(recall, 6),
        f"{prefix}_f1": round(f1, 6),
    }
    return out


def find_latest_combined(base_dir: Path) -> Path:
    # look for outputs/*/combined_results_*.csv under base_dir
    cand_dirs = sorted((base_dir / "outputs").iterdir(), reverse=True) if (base_dir / "outputs").exists() else []
    for d in cand_dirs:
        if not d.is_dir():
            continue
        for f in d.glob("combined_results_*.csv"):
            return f
    return None


def load_combined(path: Path) -> List[Dict[str, str]]:
    rows = []
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            rows.append(r)
    return rows


def write_single_row_csv(path: Path, row: Dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)


__all__ = [
    "_as_bool",
    "safe_div",
    "compute_binary_metrics",
    "find_latest_combined",
    "load_combined",
    "write_single_row_csv",
]
