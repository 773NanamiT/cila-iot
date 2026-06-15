import sys
from pathlib import Path
import tempfile

# ensure repo root is importable when tests are executed from other CWDs
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from evaluation.metrics.metrics_utils import (
    _as_bool,
    compute_binary_metrics,
    write_single_row_csv,
    load_combined,
)


def test_as_bool_variants():
    assert _as_bool(True) is True
    assert _as_bool(False) is False
    assert _as_bool("true") is True
    assert _as_bool("False") is False
    assert _as_bool("1") is True
    assert _as_bool("0") is False
    assert _as_bool("") is False
    assert _as_bool(None) is False


def test_compute_binary_metrics_basic():
    golds = [True, False, True, False]
    preds = [True, True, False, False]
    out = compute_binary_metrics(golds, preds, "test")
    assert out["test_tp"] == 1
    assert out["test_fp"] == 1
    assert out["test_fn"] == 1
    assert out["test_tn"] == 1
    assert abs(out["test_precision"] - 0.5) < 1e-6
    assert abs(out["test_recall"] - 0.5) < 1e-6
    assert abs(out["test_f1"] - 0.5) < 1e-6


def test_write_and_load_csv_roundtrip(tmp_path):
    out = tmp_path / "metrics"
    row = {"a": 1, "b": "x"}
    write_single_row_csv(out / "one.csv", row)
    # ensure file exists and can be loaded via load_combined
    loaded = load_combined(out / "one.csv")
    assert isinstance(loaded, list)
    assert loaded[0]["a"] == "1"
    assert loaded[0]["b"] == "x"
