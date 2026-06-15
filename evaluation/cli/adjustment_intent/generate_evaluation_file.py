#!/usr/bin/env python3
"""
調整要求の意図保持性評価用ファイル生成ツール

combined_results_*.csv からユーザ意図と出力意図を抜き出し、
手動比較用のCSVテンプレートを生成します。

出力先 (デフォルト): {run_dir}/adjustment/intent_preservation/adjustment_intent_preservation_evaluation.csv

カラム:
- scenario: シナリオID
- scenario_user_intent: シナリオで定義されたユーザ意図 (combined_results.user_intent)
- predicted_user_intent: 出力されたユーザ意図 (combined_results.intent_pred を文字列化)
- preserved: 意図が保持されているか (手動で True/False を記入)
- notes: 任意のメモ
"""

import argparse
import csv
import json
from pathlib import Path
from typing import Any, Dict, List, Optional


def load_combined_results(combined_csv: Path) -> List[Dict[str, Any]]:
    if not combined_csv.exists():
        raise FileNotFoundError(f"combined_results not found: {combined_csv}")
    rows: List[Dict[str, Any]] = []
    with open(combined_csv, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    return rows


def normalize_intent_pred(value: str) -> str:
    """intent_pred は JSON文字列のリストであることが多いのでフラットに結合する"""
    if not value:
        return ""
    try:
        parsed = json.loads(value)
        if isinstance(parsed, list):
            return "; ".join([str(x) for x in parsed])
        return str(parsed)
    except Exception:
        return value


def generate_evaluation_file(run_dir: str, output_path: Optional[str] = None) -> Path:
    run_dir_path = Path(run_dir).resolve()
    # もっとも新しい combined_results_*.csv を選択
    combined_candidates = sorted(run_dir_path.glob("combined_results_*.csv"))
    if not combined_candidates:
        raise FileNotFoundError(f"combined_results_*.csv not found in {run_dir_path}")
    combined_csv = combined_candidates[-1]

    results = load_combined_results(combined_csv)

    # 出力パス
    if output_path:
        output_path = Path(output_path)
    else:
        output_path = run_dir_path / "adjustment" / "intent_preservation" / "adjustment_intent_preservation_evaluation.csv"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "scenario",
            "scenario_user_intent",
            "predicted_user_intent",
            "preserved",
            "notes",
        ])
        for row in results:
            scenario = row.get("scenario_id", "").strip()
            scenario_intent = row.get("user_intent", "").strip()
            predicted_intent = normalize_intent_pred(row.get("intent_pred", "").strip())
            writer.writerow([scenario, scenario_intent, predicted_intent, "", ""])

    print(f"✓ 評価ファイルを生成しました: {output_path}")
    print("対象シナリオ数:", len(results))
    print()
    print("その後、次のコマンドで評価指標を計算します:")
    print(f"  python3 evaluation/cli/calculate_adjustment_intent_preservation_metrics.py --eval-file {output_path}")
    return output_path


def main():
    parser = argparse.ArgumentParser(description="調整要求の意図保持性評価用ファイルを生成")
    parser.add_argument("--run-dir", required=True, help="評価結果フォルダ (例: evaluation/results/runs/...) または実験メソッドフォルダ")
    parser.add_argument("--output", default=None, help="出力ファイルパス (省略時はデフォルトパス)")
    args = parser.parse_args()

    generate_evaluation_file(run_dir=args.run_dir, output_path=args.output)
    print("\n✅ 完了")


if __name__ == "__main__":
    main()
