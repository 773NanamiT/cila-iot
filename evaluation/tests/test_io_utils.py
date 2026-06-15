import csv
from pathlib import Path

from evaluation.utils.io import load_results_csv, try_load_yaml


def test_load_results_csv_and_try_load_yaml(tmp_path):
    d = tmp_path / "scen"
    d.mkdir()
    p = d / "results.csv"
    with open(p, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["a", "b"])
        writer.writerow(["1", "2"])

    rows = load_results_csv(p)
    assert isinstance(rows, list)
    assert rows and rows[0]["a"] == "1"

    y = d / "gold.yaml"
    y.write_text("key: value", encoding="utf-8")
    data = try_load_yaml(y)
    assert data.get("key") == "value"
