#!/usr/bin/env python3
"""
調整解消性評価を複数プロンプト手法でまとめて計算し、比較CSVを出力するツール。

想定フロー:
1. run_comparative_evaluation.py で実験を実行し、各メソッドフォルダ配下に結果を生成
2. evaluation/tools/generators/resolution_template.py で評価テンプレートを自動生成
3. 人手で resolution 列に True/False を記入
4. このツール (run.py) で全メソッド分のメトリクスと比較CSVを生成

Usage:
  python3 run.py --experiment-dir evaluation/results/comparative_evaluation/20251214/120000
"""

import argparse
import csv
import sys
import os
from pathlib import Path
from typing import Dict, Optional

# Set evaluation context flag for prompt loader
os.environ["CILA_USE_EVALUATION_PROMPTS"] = "1"

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from evaluation.cli.run_comparative_evaluation import PROMPT_METHODS
from evaluation.tools.metrics.resolution import calculate_confusion_matrix, load_evaluation_results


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
        writer.writerow([
            "resolution_tp", "resolution_fp", "resolution_fn", "resolution_tn",
            "resolution_precision", "resolution_recall", "resolution_f1"
        ])
        writer.writerow([
            cm.tp, cm.fp, cm.fn, cm.tn,
            f"{cm.precision():.4f}", f"{cm.recall():.4f}", f"{cm.f1_score():.4f}"
        ])
    print(f"✓ {resolution_csv}")
    
    return {
        "method": method_dir.name,
        "tp": cm.tp,
        "fp": cm.fp,
        "fn": cm.fn,
        "tn": cm.tn,
        "precision": cm.precision(),
        "recall": cm.recall(),
        "f1": cm.f1_score(),
        "total": total,
        "evaluated": cm.tp + cm.fp,
        "unevaluated": unevaluated,
    }


def main():
    parser = argparse.ArgumentParser(description="調整要求の解消性評価をまとめて計算")
    parser.add_argument("--experiment-dir", required=True, help="comparative_evaluation の結果ディレクトリ")
    args = parser.parse_args()

    experiment_dir = Path(args.experiment_dir).resolve()
    if not experiment_dir.exists():
        print(f"❌ ディレクトリが見つかりません: {experiment_dir}")
        return 1

    print(f"📁 処理中: {experiment_dir}\n")

    # 各メソッドのメトリクスを計算
    all_metrics = []
    for method_key in PROMPT_METHODS.keys():
        method_dir = experiment_dir / method_key
        if not method_dir.exists():
            print(f"⚠️  {method_key} ディレクトリが見つかりません")
            continue
        
        print(f"Processing {method_key}...")
        metrics = calculate_for_method(method_dir)
        if metrics:
            all_metrics.append(metrics)

    # 比較用CSVを生成
    if all_metrics:
        comparison_csv = experiment_dir / "comparison_resolution.csv"
        with open(comparison_csv, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=all_metrics[0].keys())
            writer.writeheader()
            writer.writerows(all_metrics)
        print(f"\n✓ 比較ファイル: {comparison_csv}")
    
    print(f"\n✅ 完了")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
