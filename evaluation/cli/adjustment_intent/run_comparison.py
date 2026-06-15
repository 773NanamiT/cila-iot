#!/usr/bin/env python3
"""
意図保持性 (intent_preservation) の手動評価結果をまとめて計算し、
各メソッドの intent_preservation.csv と比較用 comparison_intent_preservation.csv を生成する。

想定フロー:
1) run_comparative_evaluation.py ... で実行 → 各メソッド配下に evaluation/adjustment_intent_preservation_evaluation.csv を自動生成（要対応）
2) 人手で preserved を記入
3) 本スクリプトを実行
"""

import argparse
import csv
import sys
from pathlib import Path
from typing import Dict, Optional

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from evaluation.cli.adjustment_intent.calculate_metrics import (
    calculate_confusion_matrix,
    load_evaluation_results,
)
from evaluation.cli.comparative.run_comparative_evaluation import PROMPT_METHODS


def calculate_for_method(method_dir: Path) -> Optional[Dict[str, float]]:
    eval_file = method_dir / "adjustment" / "intent_preservation" / "evaluation" / "adjustment_intent_preservation_evaluation.csv"
    if not eval_file.exists():
        print(f"⚠️  evaluation file not found: {eval_file}")
        return None

    results = load_evaluation_results(eval_file)
    total = len(results["scenarios"])
    cm, unevaluated = calculate_confusion_matrix(results["preserved"], total)

    target_dir = eval_file.parent.parent
    target_dir.mkdir(parents=True, exist_ok=True)
    out_csv = target_dir / "intent_preservation.csv"
    with open(out_csv, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "intent_tp",
            "intent_fp",
            "intent_fn",
            "intent_tn",
            "intent_precision",
            "intent_recall",
            "intent_f1",
            "evaluated",
            "unevaluated",
            "total_scenarios",
        ])
        writer.writerow([
            cm.tp,
            cm.fp,
            cm.fn,
            cm.tn,
            f"{cm.precision():.4f}",
            f"{cm.recall():.4f}",
            f"{cm.f1():.4f}",
            cm.tp + cm.fp,
            unevaluated,
            total,
        ])

    return {
        "tp": cm.tp,
        "fp": cm.fp,
        "fn": cm.fn,
        "tn": cm.tn,
        "precision": cm.precision(),
        "recall": cm.recall(),
        "f1": cm.f1(),
        "evaluated": cm.tp + cm.fp,
        "unevaluated": unevaluated,
        "total": total,
    }


def save_comparison(experiment_dir: Path, metrics: Dict[str, Dict[str, float]]):
    if not metrics:
        print("⚠️  No metrics to save")
        return

    summary_dir = experiment_dir / "adjustment" / "intent_preservation"
    summary_dir.mkdir(parents=True, exist_ok=True)

    header = [
        "method",
        "intent_tp",
        "intent_fp",
        "intent_fn",
        "intent_tn",
        "intent_precision",
        "intent_recall",
        "intent_f1",
        "evaluated",
        "unevaluated",
        "total_scenarios",
    ]

    rows = []
    for method, m in metrics.items():
        rows.append([
            method,
            m["tp"],
            m["fp"],
            m["fn"],
            m["tn"],
            f"{m['precision']:.4f}",
            f"{m['recall']:.4f}",
            f"{m['f1']:.4f}",
            m["evaluated"],
            m["unevaluated"],
            m["total"],
        ])

    with open(summary_dir / "intent_preservation.csv", "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)

    with open(experiment_dir / "comparison_intent_preservation.csv", "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)

    print(f"✓ Saved: {summary_dir / 'intent_preservation.csv'}")
    print(f"✓ Saved: {experiment_dir / 'comparison_intent_preservation.csv'}")


def main():
    parser = argparse.ArgumentParser(description="Compute intent preservation metrics for all methods and save comparison CSVs")
    parser.add_argument("--experiment-dir", required=True, help="Path to experiment dir")
    parser.add_argument("--methods", default=",".join(PROMPT_METHODS.keys()), help="Comma-separated methods (default: all)")
    args = parser.parse_args()

    experiment_dir = Path(args.experiment_dir).resolve()
    if not experiment_dir.exists():
        print(f"❌ experiment-dir not found: {experiment_dir}")
        sys.exit(1)

    methods = [m.strip() for m in args.methods.split(",") if m.strip()]
    print("=== Intent Preservation Metrics ===")
    print(f"Experiment: {experiment_dir}")
    print(f"Methods: {', '.join(methods)}")

    metrics: Dict[str, Dict[str, float]] = {}
    for method in methods:
        method_dir = experiment_dir / method
        if not method_dir.exists():
            print(f"⚠️  method dir not found: {method_dir}")
            continue
        print(f"\n► {method}")
        res = calculate_for_method(method_dir)
        if res:
            metrics[method] = res
            print(f"  TP={res['tp']}, FP={res['fp']}, P={res['precision']:.4f}, R={res['recall']:.4f}, F1={res['f1']:.4f}")

    save_comparison(experiment_dir, metrics)
    print("\n✅ Done")


if __name__ == "__main__":
    main()
