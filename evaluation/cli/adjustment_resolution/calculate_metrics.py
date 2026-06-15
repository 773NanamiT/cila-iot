#!/usr/bin/env python3
"""
調整要求の解消性評価指標計算ツール

手動評価されたファイルから P, R, F1 を計算します

使用方法:
    python3 evaluation/cli/calculate_adjustment_resolution_metrics.py --eval-file path/to/adjustment_resolution_evaluation.csv
"""

import argparse
import csv
from pathlib import Path
from typing import Dict, Tuple
from dataclasses import dataclass


@dataclass
class ConfusionMatrix:
    """混同行列 (TP, FP, FN, TN)"""
    tp: int = 0
    fp: int = 0
    fn: int = 0
    tn: int = 0
    
    def precision(self) -> float:
        """精度 (Precision) = TP / (TP + FP)"""
        if self.tp + self.fp == 0:
            return 0.0
        return self.tp / (self.tp + self.fp)
    
    def recall(self) -> float:
        """再現率 (Recall) = TP / (TP + FN)"""
        if self.tp + self.fn == 0:
            return 0.0
        return self.tp / (self.tp + self.fn)
    
    def f1_score(self) -> float:
        """F1スコア"""
        p = self.precision()
        r = self.recall()
        if p + r == 0:
            return 0.0
        return 2 * (p * r) / (p + r)


def parse_boolean(value: str) -> bool:
    """文字列をBoolean値に変換"""
    if not value:
        return None
    value = value.strip().lower()
    if value in ('true', '1', 'yes', 'y'):
        return True
    elif value in ('false', '0', 'no', 'n'):
        return False
    else:
        raise ValueError(f"無効なBoolean値: {value}")


def load_evaluation_results(eval_file: Path) -> Dict[str, Dict]:
    """
    評価ファイルから結果を読み込み
    
    Returns:
        {
            'scenarios': [...],
            'resolved': [...],
            'constraints_count': int
        }
    """
    scenarios = []
    resolved = []
    constraints_count = 0
    
    with open(eval_file, encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            scenario = row.get('scenario', '').strip()
            constraints = row.get('constraints', '').strip()
            
            if not constraints:
                continue  # 制約がない場合はスキップ
            
            scenarios.append(scenario)
            constraints_count += len([c.strip() for c in constraints.split(',') if c.strip()])
            
            try:
                resolved_val = parse_boolean(row.get('resolved', ''))
                resolved.append(resolved_val)
            except ValueError:
                print(f"警告: {scenario}のresolvedの値が無効です: {row.get('resolved', '')}")
                resolved.append(None)
    
    return {
        'scenarios': scenarios,
        'resolved': resolved,
        'constraints_count': constraints_count
    }


def calculate_confusion_matrix(evaluated_results: list, total_scenarios: int) -> ConfusionMatrix:
    """
    評価結果から混同行列を計算
    
    Args:
        evaluated_results: [True/False/None, ...] のリスト
        total_scenarios: 全シナリオ数
    
    Returns:
        ConfusionMatrix
    """
    # 評価済みの結果
    tp = sum(1 for x in evaluated_results if x is True)  # 実際に解消している
    fp = sum(1 for x in evaluated_results if x is False)  # 解消していないのに解消したと判定
    
    # 未評価
    unevaluated = sum(1 for x in evaluated_results if x is None)
    fn = total_scenarios - len(evaluated_results)  # 制約が検出されなかったか未評価
    
    # TN: 制約がない場合（この指標では使用しない、デフォルト0）
    tn = 0
    
    return ConfusionMatrix(tp=tp, fp=fp, fn=fn, tn=tn), unevaluated


def print_metrics(cm: ConfusionMatrix, unevaluated: int, total_scenarios: int):
    """
    メトリクスを見やすく出力
    """
    print(f"\n{'='*80}")
    print(f"調整要求の解消性評価")
    print(f"{'='*80}")
    
    evaluated = cm.tp + cm.fp
    print(f"対象シナリオ数: {total_scenarios}")
    print(f"評価済み: {evaluated}")
    print(f"未評価: {unevaluated}")
    
    print(f"\n混同行列:")
    print(f"  TP (True Positive): {cm.tp}  - 調整要求が制約を解消している")
    print(f"  FP (False Positive): {cm.fp}  - 調整要求が制約を解消していない")
    print(f"  FN (False Negative): {cm.fn}  - 評価対象外（制約なし等）")
    print(f"  TN (True Negative): {cm.tn}  - 該当なし")
    
    print(f"\n評価指標:")
    print(f"  Precision (精度):  {cm.precision():.4f}")
    print(f"  Recall (再現率):   {cm.recall():.4f}")
    print(f"  F1 Score:        {cm.f1_score():.4f}")
    
    if evaluated > 0:
        accuracy = (cm.tp + cm.tn) / (cm.tp + cm.fp + cm.tn + cm.fn) if (cm.tp + cm.fp + cm.tn + cm.fn) > 0 else 0
        print(f"  Accuracy (正解率): {accuracy:.4f}")


def main():
    parser = argparse.ArgumentParser(
        description='調整要求の解消性評価指標を計算'
    )
    parser.add_argument(
        '--eval-file',
        type=str,
        required=True,
        help='手動評価されたCSVファイル'
    )
    parser.add_argument(
        '--output',
        type=str,
        default=None,
        help='結果を保存するJSONファイル (オプション)'
    )
    
    args = parser.parse_args()
    eval_file = Path(args.eval_file)
    
    if not eval_file.exists():
        print(f"❌ ファイルが見つかりません: {eval_file}")
        return
    
    print(f"📄 評価ファイルを読み込み中: {eval_file}")
    
    try:
        results = load_evaluation_results(eval_file)
    except Exception as e:
        print(f"❌ ファイル読み込みエラー: {e}")
        raise
    
    # メトリクスを計算
    cm, unevaluated = calculate_confusion_matrix(
        results['resolved'],
        len(results['scenarios'])
    )
    
    # メトリクスを表示
    print_metrics(cm, unevaluated, len(results['scenarios']))
    
    # 評価ファイルのパスから adjustment/resolution/ ディレクトリを取得
    # 例: .../adjustment/resolution/evaluation/adjustment_resolution_evaluation.csv
    #  → .../adjustment/resolution/
    eval_file_path = eval_file.resolve()
    
    # パスに 'adjustment' と 'resolution' フォルダが含まれているかを確認
    if 'adjustment' in eval_file_path.parts and 'resolution' in eval_file_path.parts:
        # パスから 'adjustment' と 'resolution' のインデックスを取得
        parts_list = list(eval_file_path.parts)
        adjustment_idx = parts_list.index('adjustment')
        # adjustment フォルダまでのパスを取得して、adjustment/resolution を再構築
        run_dir = Path(*parts_list[:adjustment_idx])
        adjustment_resolution_dir = run_dir / 'adjustment' / 'resolution'
    else:
        # フォールバック: evaluation フォルダから2階層上（adjustment/resolution 相当）
        adjustment_resolution_dir = eval_file.parent.parent.parent
    
    adjustment_resolution_dir.mkdir(parents=True, exist_ok=True)
    
    # adjustment/resolution/resolution.csv を自動出力
    resolution_csv = adjustment_resolution_dir / 'resolution.csv'
    with open(resolution_csv, 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([
            'resolution_tp',
            'resolution_fp',
            'resolution_fn',
            'resolution_tn',
            'resolution_precision',
            'resolution_recall',
            'resolution_f1'
        ])
        writer.writerow([
            cm.tp,
            cm.fp,
            cm.fn,
            cm.tn,
            f'{cm.precision():.4f}',
            f'{cm.recall():.4f}',
            f'{cm.f1_score():.4f}'
        ])
    
    print(f"\n✓ 結果をCSV形式で保存: {resolution_csv}")
    
    # JSON出力（オプション）
    if args.output:
        import json
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        metrics = {
            'tp': cm.tp,
            'fp': cm.fp,
            'fn': cm.fn,
            'tn': cm.tn,
            'precision': cm.precision(),
            'recall': cm.recall(),
            'f1_score': cm.f1_score(),
            'evaluated': cm.tp + cm.fp,
            'unevaluated': unevaluated,
            'total': len(results['scenarios']),
            'constraints_count': results['constraints_count']
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(metrics, f, indent=2, ensure_ascii=False)
        
        print(f"✓ 結果をJSON形式で保存: {output_path}")
    
    print(f"\n✅ 完了")


if __name__ == '__main__':
    main()
