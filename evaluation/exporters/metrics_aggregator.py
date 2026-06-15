import os
import csv
import json


def aggregate_metrics(out_dir: str):
    """Read `results.csv` under out_dir and produce simple metrics CSV."""
    path = os.path.join(out_dir, "results.csv")
    metrics = {"total_runs": 0, "hard_violations": 0, "soft_violations": 0}
    if not os.path.exists(path):
        return metrics

    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            metrics["total_runs"] += 1
            try:
                crit = json.loads(r.get("critical_conflict") or "{}")
                if crit:
                    metrics["hard_violations"] += 1
            except Exception:
                pass
            try:
                flex = json.loads(r.get("flexible_conflict") or "{}")
                if flex:
                    metrics["soft_violations"] += 1
            except Exception:
                pass

    mpath = os.path.join(out_dir, "metrics.csv")
    with open(mpath, "w", encoding="utf-8", newline="") as mf:
        mw = csv.writer(mf)
        mw.writerow(["metric", "value"])
        for k, v in metrics.items():
            mw.writerow([k, v])

    return metrics


__all__ = ["aggregate_metrics"]
