import csv
import os
import sys
from pathlib import Path

import pytest

# ensure repo root is on sys.path so `import evaluation` works when pytest
# is invoked from different working directories
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from evaluation.exporters import csv_writer


def test_ensure_dir_creates(tmp_path):
    d = tmp_path / "nested" / "dir"
    csv_writer.ensure_dir(str(d))
    assert d.exists() and d.is_dir()


def test_append_run_result_writes_csv(tmp_path):
    out = str(tmp_path)
    scenario_id = "nonexistent_scenario"
    csv_writer.append_run_result(out, scenario_id, 0, "do something", {}, {}, {})

    path = Path(out) / "results.csv"
    assert path.exists()

    with open(path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    assert len(rows) == 1
    row = rows[0]
    assert row["scenario_id"] == scenario_id
    # header includes at least these fields
    for k in ("timestamp", "user_command", "adjustment_request"):
        assert k in reader.fieldnames
