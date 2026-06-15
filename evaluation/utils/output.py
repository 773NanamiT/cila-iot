import csv
import json
from pathlib import Path
from typing import List

from evaluation.metrics.legacy.evaluator_excel import write_results_to_excel


def write_aggregate_excel(out_dir: Path, aggregate_row: List[dict]):
    out_xlsx = out_dir / "evaluation_results.xlsx"
    write_results_to_excel([aggregate_row], filename=str(out_xlsx))
    return out_xlsx


def write_aggregate_csv(out_dir: Path, metrics: dict):
    csvp = out_dir / "evaluation_results.csv"
    with open(csvp, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        headers = ["metric", "value"]
        w.writerow(headers)
        for k, v in metrics.items():
            w.writerow([k, v])
    return csvp


def write_details_csv(out_dir: Path, results: List[dict]):
    detail_csv = out_dir / "evaluation_details.csv"
    with open(detail_csv, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        headers = [
            "scenario_id",
            "hard_gt","hard_pred",
            "soft_gt","soft_pred",
            "cons_gt","cons_pred",
            "adj_needed_gt","adj_generated",
            "intent_gt","pred_intent","user_request","adjustment_requests"
        ]
        w.writerow(headers)
        for r in results:
            intent_gt = ",".join(r.get("intent_gt") or [])
            pred_intent = json.dumps(r.get("pred_intent_list") or [], ensure_ascii=False)
            user_req = r.get("user_request") or ""
            adj_reqs = json.dumps(r.get("adjustment_requests") or [], ensure_ascii=False)
            w.writerow([
                r.get("scenario_id"),
                r.get("hard_gt"), r.get("hard_pred"),
                r.get("soft_gt"), r.get("soft_pred"),
                r.get("cons_gt"), r.get("cons_pred"),
                r.get("adj_needed_gt"), r.get("adjustment_generated"),
                intent_gt, pred_intent, user_req, adj_reqs
            ])
    return detail_csv


__all__ = ["write_aggregate_excel", "write_aggregate_csv", "write_details_csv"]
