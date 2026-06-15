import os
import sys

# ensure evaluation package and nested 'metrics' are importable
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
EVAL_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
if EVAL_DIR not in sys.path:
    sys.path.insert(0, EVAL_DIR)

from evaluation.analysis.aggregation.aggregator_logic import safe_bool


def test_safe_bool_various():
    assert safe_bool(None) is False
    assert safe_bool(True) is True
    assert safe_bool("true") is True
    assert safe_bool("1") is True
    assert safe_bool("   ") is False
    assert safe_bool('{"conflict": true}') is True
    assert safe_bool('{"conflict": false}') is False
