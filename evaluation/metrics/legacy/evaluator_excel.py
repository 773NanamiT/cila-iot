"""
CILA-IoT Evaluation Module
Includes:
- Constraint Violation Evaluation
- Adjustment Necessity / Resolution Evaluation
- Intent Preservation Evaluation
- Excel Output (openpyxl)

This module provides `evaluate_scenario` and `write_results_to_excel`.
"""
import os
from typing import List, Dict
try:
    from openpyxl import Workbook
    _HAS_OPENPYXL = True
except Exception:
    Workbook = None
    _HAS_OPENPYXL = False

############################################
# Utility: Precision / Recall / F1
############################################
def calc_precision_recall_f1(tp: int, fp: int, fn: int):
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
    return precision, recall, f1


############################################
# Count-returning variants for aggregation
############################################
def constraint_violation_counts(gt: Dict[str, bool], pred: Dict[str, bool]):
    """Return (tp, fp, fn) counts for violation categories present in gt keys."""
    keys = list(gt.keys())
    tp = sum(1 for k in keys if gt.get(k) and pred.get(k))
    fp = sum(1 for k in keys if (not gt.get(k)) and pred.get(k))
    fn = sum(1 for k in keys if gt.get(k) and (not pred.get(k)))
    return tp, fp, fn


def necessity_counts(gt_needed: bool, pred_generated: bool):
    tp = 1 if gt_needed and pred_generated else 0
    fp = 1 if (not gt_needed) and pred_generated else 0
    fn = 1 if gt_needed and (not pred_generated) else 0
    return tp, fp, fn


def resolution_counts(gt_resolved: bool, pred_resolved: bool):
    tp = 1 if gt_resolved and pred_resolved else 0
    fp = 1 if (not gt_resolved) and pred_resolved else 0
    fn = 1 if gt_resolved and (not pred_resolved) else 0
    return tp, fp, fn


def intent_counts(gt_intent: List[str], pred_intent: List[str]):
    gt_set = set(gt_intent or [])
    pred_set = set(pred_intent or [])
    tp = len(gt_set & pred_set)
    fp = len(pred_set - gt_set)
    fn = len(gt_set - pred_set)
    return tp, fp, fn

############################################
# Constraint Violation Evaluation
############################################
def evaluate_constraint_violation(gt: Dict[str, bool], pred: Dict[str, bool]):
    keys = list(gt.keys())
    tp = sum(1 for k in keys if gt.get(k) and pred.get(k))
    fp = sum(1 for k in keys if (not gt.get(k)) and pred.get(k))
    fn = sum(1 for k in keys if gt.get(k) and (not pred.get(k)))
    return calc_precision_recall_f1(tp, fp, fn)

############################################
# Adjustment Necessity
############################################
def evaluate_necessity(gt_needed: bool, pred_generated: bool):
    tp = 1 if gt_needed and pred_generated else 0
    fp = 1 if (not gt_needed) and pred_generated else 0
    fn = 1 if gt_needed and (not pred_generated) else 0
    return calc_precision_recall_f1(tp, fp, fn)

############################################
# Adjustment Resolution
############################################
def evaluate_resolution(gt_resolved: bool, pred_resolved: bool):
    tp = 1 if gt_resolved and pred_resolved else 0
    fp = 1 if (not gt_resolved) and pred_resolved else 0
    fn = 1 if gt_resolved and (not pred_resolved) else 0
    return calc_precision_recall_f1(tp, fp, fn)

############################################
# Intent Preservation
############################################
def evaluate_intent(gt_intent: List[str], pred_intent: List[str]):
    gt_set = set(gt_intent or [])
    pred_set = set(pred_intent or [])
    tp = len(gt_set & pred_set)
    fp = len(pred_set - gt_set)
    fn = len(gt_set - pred_set)
    return calc_precision_recall_f1(tp, fp, fn)

############################################
# Excel Output
############################################
def write_results_to_excel(results: List[Dict], filename="evaluation_results.xlsx"):
    """
    If openpyxl is available, write an .xlsx workbook. Otherwise, write a CSV fallback.
    """
    headers = [
        "scenario_id",
        "hard_gt", "hard_pred",
        "soft_gt", "soft_pred",
        "cons_gt", "cons_pred",
        "vio_precision", "vio_recall", "vio_f1",
        "adj_needed_gt", "adj_generated",
        "nec_precision", "nec_recall",
        "res_precision", "res_recall",
        "intent_gt", "intent_pred",
        "intent_precision", "intent_recall"
    ]

    if _HAS_OPENPYXL:
        wb = Workbook()
        ws = wb.active
        ws.title = "evaluation"
        ws.append(headers)
        for r in results:
            ws.append([
                r.get("scenario_id"),
                r.get("hard_gt"), r.get("hard_pred"),
                r.get("soft_gt"), r.get("soft_pred"),
                r.get("cons_gt"), r.get("cons_pred"),
                r.get("vio_prec"), r.get("vio_rec"), r.get("vio_f1"),
                r.get("adj_needed_gt"), r.get("adj_generated"),
                r.get("nec_prec"), r.get("nec_rec"),
                r.get("res_prec"), r.get("res_rec"),
                ",".join(r.get("intent_gt") or []), ",".join(r.get("intent_pred") or []),
                r.get("intent_prec"), r.get("intent_rec")
            ])
        wb.save(filename)
    else:
        # CSV fallback
        import csv
        csv_fn = os.path.splitext(filename)[0] + ".csv"
        with open(csv_fn, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            for r in results:
                writer.writerow([
                    r.get("scenario_id"),
                    r.get("hard_gt"), r.get("hard_pred"),
                    r.get("soft_gt"), r.get("soft_pred"),
                    r.get("cons_gt"), r.get("cons_pred"),
                    r.get("vio_prec"), r.get("vio_rec"), r.get("vio_f1"),
                    r.get("adj_needed_gt"), r.get("adj_generated"),
                    r.get("nec_prec"), r.get("nec_rec"),
                    r.get("res_prec"), r.get("res_rec"),
                    ",".join(r.get("intent_gt") or []), ",".join(r.get("intent_pred") or []),
                    r.get("intent_prec"), r.get("intent_rec")
                ])
        print(f"openpyxl not installed; wrote CSV fallback: {csv_fn}")

############################################
# Main Evaluation Entry
############################################
def evaluate_scenario(s: Dict):
    # expected structure: s["gt"] and s["pred"] exist
    # Constraint Violation
    vio_prec, vio_rec, vio_f1 = evaluate_constraint_violation(
        s["gt"].get("violations", {}),
        s["pred"].get("violations", {})
    )

    # Necessity
    nec_prec, nec_rec, _ = evaluate_necessity(
        s["gt"].get("adjustment_needed", False),
        s["pred"].get("adjustment_generated", False)
    )

    # Resolution
    res_prec, res_rec, _ = evaluate_resolution(
        s["gt"].get("resolved", False),
        s["pred"].get("resolved", False)
    )

    # Intent
    intent_prec, intent_rec, _ = evaluate_intent(
        s["gt"].get("intent", []),
        s["pred"].get("intent", [])
    )

    return {
        "scenario_id": s.get("scenario_id"),
        "hard_gt": s["gt"].get("violations", {}).get("hard"),
        "hard_pred": s["pred"].get("violations", {}).get("hard"),
        "soft_gt": s["gt"].get("violations", {}).get("soft"),
        "soft_pred": s["pred"].get("violations", {}).get("soft"),
        "cons_gt": s["gt"].get("violations", {}).get("consistency"),
        "cons_pred": s["pred"].get("violations", {}).get("consistency"),
        "vio_prec": vio_prec,
        "vio_rec": vio_rec,
        "vio_f1": vio_f1,
        "adj_needed_gt": s["gt"].get("adjustment_needed"),
        "adj_generated": s["pred"].get("adjustment_generated"),
        "nec_prec": nec_prec,
        "nec_rec": nec_rec,
        "res_prec": res_prec,
        "res_rec": res_rec,
        "intent_gt": s["gt"].get("intent", []),
        "intent_pred": s["pred"].get("intent", []),
        "intent_prec": intent_prec,
        "intent_rec": intent_rec,
    }
