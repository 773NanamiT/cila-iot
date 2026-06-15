import csv
from pathlib import Path
from typing import Dict


def read_single_metric_csv(path: Path) -> Dict[str, str]:
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            return r
    return {}


def collect_method_metrics(method_dir: Path) -> Dict[str, str]:
    out = {"method": method_dir.name}
    det_dir = method_dir / "metrics" / "detection"
    adj_dir = method_dir / "metrics" / "adjustment"

    for kind in ("hard", "soft", "cons"):
        p = det_dir / f"{kind}.csv"
        data = read_single_metric_csv(p)
        for k, v in data.items():
            out[f"{kind}_{k}"] = v

    p = adj_dir / "adjustment.csv"
    data = read_single_metric_csv(p)
    for k, v in data.items():
        out[f"adjust_{k}"] = v

    return out


def find_latest_base(root: Path) -> Path:
    cand = [p for p in root.iterdir() if p.is_dir()]
    if not cand:
        return None
    cand_sorted = sorted(cand, key=lambda x: x.name, reverse=True)
    return cand_sorted[0]


def run_aggregate(base: Path):
    methods = [p for p in sorted(base.iterdir()) if p.is_dir()]
    rows = []
    all_keys = set()
    for m in methods:
        metrics = collect_method_metrics(m)
        rows.append(metrics)
        all_keys.update(metrics.keys())

    metrics_root = base / "metrics"
    det_root = metrics_root / "detection"
    adj_root = metrics_root / "adjustment"
    det_root.mkdir(parents=True, exist_ok=True)
    adj_root.mkdir(parents=True, exist_ok=True)

    kinds = ["hard", "soft", "cons"]
    for kind in kinds:
        header = [f"{kind}_tp", f"{kind}_fp", f"{kind}_fn", f"{kind}_tn",
                  f"{kind}_precision", f"{kind}_recall", f"{kind}_f1"]
        outp = det_root / f"{kind}.csv"
        with open(outp, "w", encoding="utf-8", newline="") as f:
            fieldnames = ["method"] + header
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for r in rows:
                method = r.get("method", "")
                if method == "" or method == "metrics":
                    continue
                row = {"method": method}
                for h in header:
                    alt = f"{kind}_{h}"
                    row[h] = r.get(h, r.get(alt, ""))
                writer.writerow(row)

    adj_header = ["adjust_tp", "adjust_fp", "adjust_fn", "adjust_tn",
                  "adjust_precision", "adjust_recall", "adjust_f1"]
    outp = adj_root / "adjustment.csv"
    with open(outp, "w", encoding="utf-8", newline="") as f:
        fieldnames = ["method"] + adj_header
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            method = r.get("method", "")
            if method == "" or method == "metrics":
                continue
            row = {"method": method}
            for h in adj_header:
                alt = f"adjust_{h}"
                row[h] = r.get(h, r.get(alt, ""))
            writer.writerow(row)

    out_path = base / "comparison_metrics.csv"
    cols = ["method"] + sorted(k for k in all_keys if k != "method")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=cols)
        writer.writeheader()
        for r in rows:
            method = r.get("method", "")
            if method == "" or method == "metrics":
                continue
            writer.writerow(r)

    return metrics_root, out_path


__all__ = [
    "read_single_metric_csv",
    "collect_method_metrics",
    "find_latest_base",
    "run_aggregate",
]
