from pathlib import Path

import os
import sys

# ensure evaluation package and nested 'metrics' are importable
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
EVAL_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
if EVAL_DIR not in sys.path:
    sys.path.insert(0, EVAL_DIR)

from evaluation.utils import output as writers


def test_write_aggregate_and_details(tmp_path):
    out = tmp_path
    metrics = {"a": 1, "b": 2}
    csvp = writers.write_aggregate_csv(out, metrics)
    assert Path(csvp).exists()

    rows = [{
        "scenario_id": "s1",
        "hard_gt": True,
        "hard_pred": False,
        "soft_gt": False,
        "soft_pred": False,
        "cons_gt": False,
        "cons_pred": False,
        "adj_needed_gt": False,
        "adjustment_generated": False,
        "intent_gt": [],
        "pred_intent_list": [],
        "user_request": None,
        "adjustment_requests": []
    }]
    detail = writers.write_details_csv(out, rows)
    assert Path(detail).exists()
