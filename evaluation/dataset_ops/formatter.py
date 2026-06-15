from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Iterable

DEFAULT_FIELDS = [
    "timestamp",
    "scenario_id",
    "step",
    "user_command",
    "parsed",
    "env",
    "states",
    "critical_conflict",
    "flexible_conflict",
    "final_proposal",
    "reason",
    "user_intent",
    "pred_intent",
    "adjustment_requests",
    "adjustment_generated",
    "gold_critical",
    "pred_critical",
    "gold_flexible",
    "pred_flexible",
    "gold_adjustment_needed",
    "resolution",
    "intent_preserved",
]


def _safe_json(val):
    if val is None:
        return ""
    if isinstance(val, str):
        v = val.strip()
        if (v.startswith("[") and v.endswith("]")) or (v.startswith("{") and v.endswith("}")):
            return v
        return json.dumps(v, ensure_ascii=False)
    try:
        return json.dumps(val, ensure_ascii=False)
    except Exception:
        return json.dumps(str(val), ensure_ascii=False)


def normalize_csv_file(path: Path) -> None:
    rows = []
    with path.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            newr = {k: "" for k in DEFAULT_FIELDS}
            for k, v in r.items():
                if k not in newr:
                    continue
                newr[k] = _safe_json(v)
            rows.append(newr)
    tmp = path.with_suffix(".normalized.csv")
    with tmp.open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=DEFAULT_FIELDS)
        writer.writeheader()
        for r in rows:
            writer.writerow(r)
    path.unlink()
    tmp.rename(path)


def normalize_results_csvs(outputs_root: str | Path | None = None) -> int:
    """Normalize results.csv files under outputs/ or analysis_outputs/.
    Returns count of files normalized.
    """
    root = Path(outputs_root) if outputs_root else Path(__file__).resolve().parents[2] / "outputs"
    if not root.exists():
        alt = Path(__file__).resolve().parents[2] / "analysis_outputs"
        root = alt if alt.exists() else root
    if not root.exists():
        return 0
    count = 0
    for d in sorted(root.iterdir()):
        if not d.is_dir():
            continue
        p = d / "results.csv"
        if not p.exists():
            continue
        try:
            normalize_csv_file(p)
            count += 1
        except Exception:
            # skip problematic files, keep best-effort behavior
            pass
    return count
