#!/usr/bin/env python3
"""
調整要求の意図保持性評価 指標計算ツール

手動評価済みCSV (adjustment_intent_preservation_evaluation.csv) から
Precision / Recall / F1 を計算し、intent_preservation.csv を出力します。

デフォルト出力先: {run_dir}/adjustment/intent_preservation/intent_preservation.csv
"""

import argparse
import csv
from pathlib import Path
from dataclasses import dataclass
from typing import Dict, Tuple


def parse_boolean(value: str):
    if value is None:
        return None
    v = value.strip().lower()
    if v in ("true", "1", "yes", "y", "t"):
        return True
    if v in ("false", "0", "no", "n", "f"):
        return False
    return None


def load_evaluation_results(eval_file: Path) -> Dict:
    scenarios = []
    preserved = []
    with open(eval_file, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            scenarios.append(row.get("scenario", "").strip())
            preserved.append(parse_boolean(row.get("preserved", "")))
    return {"scenarios": scenarios, "preserved": preserved}


@dataclass
class ConfusionMatrix:
    tp: int = 0
    fp: int = 0
    fn: int = 0
    tn: int = 0

    def precision(self) -> float:
        return self.tp / (self.tp + self.fp) if (self.tp + self.fp) else 0.0

    def recall(self) -> float:
        return self.tp / (self.tp + self.fn) if (self.tp + self.fn) else 0.0

    def f1(self) -> float:
        p, r = self.precision(), self.recall()
        return 2 * p * r / (p + r) if (p + r) else 0.0


def calculate_confusion_matrix(preserved_list, total_scenarios) -> Tuple[ConfusionMatrix, int]:
    tp = sum(1 for x in preserved_list if x is True)
    fp = sum(1 for x in preserved_list if x is False)
    unevaluated = sum(1 for x in preserved_list if x is None)
    fn = total_scenarios - (tp + fp + unevaluated)
    return ConfusionMatrix(tp=tp, fp=fp, fn=fn, tn=0), unevaluated


def save_metrics(eval_file: Path, cm: ConfusionMatrix, unevaluated: int, total: int):
    # 評価ファイルのパスから adjustment/intent_preservation/ を推定
    eval_path = eval_file.resolve()
    if "adjustment" in eval_path.parts and "intent_preservation" in eval_path.parts:
        parts = list(eval_path.parts)
        adj_idx = parts.index("adjustment")
        base = Path(*parts[:adj_idx])
        target_dir = base / "adjustment" / "intent_preservation"
    else:
        target_dir = eval_file.parent.parent.parent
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
    print(f"✓ 結果を保存: {out_csv}")


def main():
    parser = argparse.ArgumentParser(description="調整要求の意図保持性評価のメトリクス計算")
    parser.add_argument("--eval-file", required=True, help="adjustment_intent_preservation_evaluation.csv")
    args = parser.parse_args()

    eval_file = Path(args.eval_file)
    if not eval_file.exists():
        print(f"❌ ファイルが見つかりません: {eval_file}")
        return 1

    print(f"📄 読み込み: {eval_file}")
    results = load_evaluation_results(eval_file)
    cm, unevaluated = calculate_confusion_matrix(results["preserved"], len(results["scenarios"]))

    print("--- メトリクス ---")
    print(f"TP={cm.tp}, FP={cm.fp}, FN={cm.fn}, TN={cm.tn}")
    print(f"Precision={cm.precision():.4f}, Recall={cm.recall():.4f}, F1={cm.f1():.4f}")
    print(f"Evaluated={cm.tp + cm.fp}, Unevaluated={unevaluated}, Total={len(results['scenarios'])}")

    save_metrics(eval_file, cm, unevaluated, len(results["scenarios"]))
    print("✅ 完了")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
