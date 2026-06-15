"""
Legacy I/O utilities.

⚠️ DEPRECATED: This module is no longer used.
Please use utils/io_utils.py or utils/io.py instead.

Originally located at evaluation/io.py, moved to utils/legacy_io.py
to avoid confusion with the main utils/io.py module.
"""
import csv
from pathlib import Path
import yaml


def load_results_csv(path: Path):
    rows = []
    if not path.exists():
        return rows
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            rows.append(r)
    return rows


def try_load_yaml(path: Path):
    if not path.exists():
        return None
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


__all__ = ["load_results_csv", "try_load_yaml"]
