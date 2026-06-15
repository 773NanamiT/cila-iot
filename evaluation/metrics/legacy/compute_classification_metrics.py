#!/usr/bin/env python3
"""Compute precision/recall/F1 for hard/soft/cons predictions vs gold labels
using `evaluation/outputs/combined_all_results.csv` (or legacy `analysis_outputs/combined_all_results.csv`).
Produces a small CSV report and prints summary.
"""
import csv
from pathlib import Path
from math import isclose

ROOT = Path(__file__).resolve().parents[2]
# prefer evaluation/outputs, fall back to legacy analysis_outputs
ANALYSIS = ROOT / 'outputs'
if not ANALYSIS.exists():
    ANALYSIS = ROOT / 'analysis_outputs'
COMBINED = ANALYSIS / 'combined_all_results.csv'
OUT = ANALYSIS / 'classification_metrics.csv'

FIELDS = ['hard', 'soft', 'cons']

def to_bool(v):
    if v is None:
        return False
    s = str(v).strip()
    if not s:
        return False
    if s.lower() in ('true','1','yes'):
        return True
    # try JSON-like: '{"conflict": true}' or similar
    if '{' in s or '}' in s:
        if 'true' in s.lower():
            return True
        return False
    try:
        return bool(int(s))
    except Exception:
        return False


def safe_div(a,b):
    if b == 0:
        return 0.0
    return a / b


def f1(p,r):
    if p + r == 0:
        return 0.0
    return 2 * p * r / (p + r)


def main():
    if not COMBINED.exists():
        print('Combined results not found:', COMBINED)
        return

    rows = []
    with open(COMBINED, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for r in reader:
            rows.append(r)

    metrics = {}
    # Initialize counts
    for key in FIELDS:
        metrics[key] = {'TP':0,'FP':0,'FN':0,'TN':0}

    for r in rows:
        for key in FIELDS:
            gold_field = f'{key}_gold' if key != 'cons' else 'cons_gold'
            pred_field = f'{key}_pred' if key != 'cons' else 'cons_pred'
            gold = to_bool(r.get(gold_field))
            pred = to_bool(r.get(pred_field))
            if gold and pred:
                metrics[key]['TP'] += 1
            elif not gold and pred:
                metrics[key]['FP'] += 1
            elif gold and not pred:
                metrics[key]['FN'] += 1
            else:
                metrics[key]['TN'] += 1

    # compute precision/recall/f1
    results = []
    for key in FIELDS:
        c = metrics[key]
        prec = safe_div(c['TP'], c['TP'] + c['FP'])
        rec = safe_div(c['TP'], c['TP'] + c['FN'])
        f1_score = f1(prec, rec)
        results.append({'label': key, 'TP': c['TP'], 'FP': c['FP'], 'FN': c['FN'], 'TN': c['TN'], 'precision': round(prec,4), 'recall': round(rec,4), 'f1': round(f1_score,4)})

    # write CSV
    with open(OUT, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['label','TP','FP','FN','TN','precision','recall','f1'])
        writer.writeheader()
        for row in results:
            writer.writerow(row)

    # print summary
    print('Classification metrics written to', OUT)
    for row in results:
        print(f"Label: {row['label']}  TP={row['TP']} FP={row['FP']} FN={row['FN']} TN={row['TN']}  precision={row['precision']} recall={row['recall']} f1={row['f1']}")

if __name__ == '__main__':
    main()
