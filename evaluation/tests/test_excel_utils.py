import os
import sys
from pathlib import Path

from evaluation.metrics.excel_utils import find_metric_files


def test_find_metric_files(tmp_path):
    base = tmp_path / "metrics"
    det = base / "detection"
    adj = base / "adjustment"
    det.mkdir(parents=True)
    adj.mkdir(parents=True)

    # create two files
    (det / "hard.csv").write_text("a,b\n1,2\n", encoding="utf-8")
    (adj / "adjustment.csv").write_text("x,y\n3,4\n", encoding="utf-8")

    found = find_metric_files(base)
    assert found["hard"] is not None
    assert found["soft"] is None
    assert found["cons"] is None
    assert found["adjustment"] is not None
