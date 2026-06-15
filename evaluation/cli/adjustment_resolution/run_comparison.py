#!/usr/bin/env python3
"""
調整要求の解消性評価を各プロンプト手法でまとめて計算し、比較CSVを出力するワンコマンドツール。

使い方（例）:
  # コマンド1: 比較実行 & テンプレ生成（従来の run_comparative_evaluation を使用）
  python3 evaluation/cli/run_comparative_evaluation.py --scenarios s101,s102
  # 人手で adjustment/resolution/evaluation/adjustment_resolution_evaluation.csv を編集
  
  # コマンド2: 本ツールで全メソッド分のメトリクスと比較CSVを生成
  python3 evaluation/cli/run_adjustment_resolution_comparison.py \
    --experiment-dir evaluation/results/experiments/20251209/010513_comparative_evaluation
"""

import argparse
import csv
import sys
from pathlib import Path
from typing import Dict, Optional

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from evaluation.cli.adjustment_resolution.calculate_metrics import (
    calculate_confusion_matrix,
    load_evaluation_results,
)
from evaluation.cli.comparative.run_comparative_evaluation import PROMPT_METHODS


def calculate_for_method(method_dir: Path) -> Optional[Dict[str, float]]:
    """指定メソッドの評価CSVを読み取り、resolution.csv を出力し、メトリクスを返す"""
    eval_file = method_dir / "adjustment" / "resolution" / "evaluation" / "adjustment_resolution_evaluation.csv"
    if not eval_file.exists():
        print(f"⚠️  evaluation file not found: {eval_file}")
        return None

    results = load_evaluation_results(eval_file)
    total = len(results["scenarios"])
    cm, unevaluated = calculate_confusion_matrix(results["resolved"], total)

    resolution_dir = eval_file.parent.parent
    resolution_dir.mkdir(parents=True, exist_ok=True)
    resolution_csv = resolution_dir / "resolution.csv"

    with open(resolution_csv, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "resolution_tp",
                "resolution_fp",
                "resolution_fn",
                "resolution_tn",
                "resolution_precision",
                "resolution_recall",
                "resolution_f1",
                "evaluated",
                "unevaluated",
                "total_scenarios",
            ]
        )
        writer.writerow(
            [
                cm.tp,
                cm.fp,
                cm.fn,
                cm.tn,
                f"{cm.precision():.4f}",
                f"{cm.recall():.4f}",
                f"{cm.f1_score():.4f}",
                cm.tp + cm.fp,
                unevaluated,
                total,
            ]
        )

    return {
        "tp": cm.tp,
        "fp": cm.fp,
        "fn": cm.fn,
        "tn": cm.tn,
        "precision": cm.precision(),
        "recall": cm.recall(),
        "f1": cm.f1_score(),
        "evaluated": cm.tp + cm.fp,
        "unevaluated": unevaluated,
        "total": total,
    }


def save_comparison(experiment_dir: Path, metrics: Dict[str, Dict[str, float]]):
    """比較結果を experiment_dir と adjustment/resolution/ に出力"""
    if not metrics:
        print("⚠️  No metrics to save")
        return

    summary_dir = experiment_dir / "adjustment" / "resolution"
    summary_dir.mkdir(parents=True, exist_ok=True)

    rows = []
    for method, m in metrics.items():
        rows.append(
            [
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
            ]
        )

    header = [
        "method",
        "resolution_tp",
        "resolution_fp",
        "resolution_fn",
        "resolution_tn",
        "resolution_precision",
        "resolution_recall",
        "resolution_f1",
        "evaluated",
        "unevaluated",
        "total_scenarios",
    ]

    # adjustment/resolution/resolution.csv (まとめ)
    with open(summary_dir / "resolution.csv", "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)

    # ルート直下にも比較ファイルを出力（他の comparison_* と並べる）
    with open(experiment_dir / "comparison_resolution.csv", "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)

    print(f"✓ Saved: {summary_dir / 'resolution.csv'}")
    print(f"✓ Saved: {experiment_dir / 'comparison_resolution.csv'}")


def main():
    parser = argparse.ArgumentParser(description="Compute adjustment resolution metrics for all methods and save comparison files")
    parser.add_argument(
        "--experiment-dir",
        required=True,
        help="Path to experiment dir (e.g., evaluation/results/experiments/20251209/010513_comparative_evaluation)",
    )
    parser.add_argument(
        "--methods",
        default=",".join(PROMPT_METHODS.keys()),
        help="Comma-separated prompt methods to include (default: all)",
    )
    args = parser.parse_args()

    experiment_dir = Path(args.experiment_dir).resolve()
    if not experiment_dir.exists():
        print(f"❌ experiment-dir not found: {experiment_dir}")
        sys.exit(1)

    methods = [m.strip() for m in args.methods.split(",") if m.strip()]

    print("=== Adjustment Resolution Metrics ===")
    print(f"Experiment: {experiment_dir}")
    print(f"Methods: {', '.join(methods)}")

    metrics = {}
    for method in methods:
        method_dir = experiment_dir / method
        if not method_dir.exists():
            print(f"⚠️  method dir not found: {method_dir}")
            continue
        print(f"\n► {method}")
        result = calculate_for_method(method_dir)
        if result:
            metrics[method] = result
            print(
                f"  TP={result['tp']}, FP={result['fp']}, P={result['precision']:.4f}, R={result['recall']:.4f}, F1={result['f1']:.4f}"
            )

    save_comparison(experiment_dir, metrics)
    print("\n✅ Done")


if __name__ == "__main__":
    main()
