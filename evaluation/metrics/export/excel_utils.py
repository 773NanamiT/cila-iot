from pathlib import Path
from typing import Dict


def find_metric_files(base: Path) -> Dict[str, Path]:
    """Return dict of expected metric files (hard, soft, cons, constraint_accuracy) if present.

    Keys: 'hard','soft','cons','constraint_accuracy' -> Path or None
    """
    metrics_root = base
    files = {
        "hard": metrics_root / "detection" / "hard.csv",
        "soft": metrics_root / "detection" / "soft.csv",
        "cons": metrics_root / "detection" / "cons.csv",
        "constraint_accuracy": metrics_root / "constraint_accuracy" / "constraint_accuracy.csv",
    }
    found = {}
    for k, p in files.items():
        found[k] = p if p.exists() else None
    return found


__all__ = ["find_metric_files"]
