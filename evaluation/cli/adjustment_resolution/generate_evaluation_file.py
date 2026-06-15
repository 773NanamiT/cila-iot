#!/usr/bin/env python3
"""
調整要求の解消性評価用ファイル生成ツール

このツールは、実行済みの評価結果から調整要求と制約の比較を容易にするファイルを生成します。
生成されたファイルを基に、人間が手動で以下の比較を行います：
- 検出された各制約
- 出力された調整要求
- 調整要求がその制約を解消しているか (True/False)

使用方法:
    python3 evaluation/cli/generate_adjustment_resolution_evaluation_file.py --run-dir evaluation/results/runs/latest
    python3 evaluation/cli/generate_adjustment_resolution_evaluation_file.py --run-dir evaluation/results/runs/20251208_143000 --output custom/path.csv
"""

import argparse
import csv
import json
from pathlib import Path
from typing import Any, Dict, List, Optional
import re


def extract_constraint_violations(results_csv: Path) -> Dict[str, Any]:
    """
    results.csvから制約違反情報を抽出
    
    Returns:
        {
            'scenario': str,
            'hard_violations': List[str],
            'soft_violations': List[str],
            'consistency_violations': List[str],
            'adjustment_proposal': str,
            'final_output': str
        }
    """
    if not results_csv.exists():
        return None
    
    data = {}
    with open(results_csv, encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            # 各列のキー名を確認し、制約違反情報を抽出
            hard_violations = row.get('hard_violations', '').strip()
            soft_violations = row.get('soft_violations', '').strip()
            cons_violations = row.get('consistency_violations', '').strip()
            adjustment = row.get('adjustment_proposal', '').strip()
            final_output = row.get('final_output', '').strip()
            
            data = {
                'hard_violations': hard_violations,
                'soft_violations': soft_violations,
                'consistency_violations': cons_violations,
                'adjustment_proposal': adjustment,
                'final_output': final_output
            }
    
    return data


def load_combined_results(combined_csv: Path) -> List[Dict[str, Any]]:
    """
    combined_results_*.csvからシナリオ情報を読み込み
    """
    results = []
    if combined_csv.exists():
        with open(combined_csv, encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                results.append(row)
    return results


def parse_applicable_constraints(constraints_str: str) -> str:
    """
    applicable_constraintsフィールドから制約IDを抽出
    例: '{"Hard": ["H1"], "Soft": [], "Consistency": ["C1", "C2", "C3"]}'
      -> 'H1, C1, C2, C3'
    """
    if not constraints_str:
        return ''
    
    try:
        constraints_dict = json.loads(constraints_str.replace("'", '"'))
        all_constraints = []
        for category in ['Hard', 'Soft', 'Consistency']:
            if category in constraints_dict:
                all_constraints.extend(constraints_dict[category])
        return ', '.join(all_constraints)
    except:
        return ''


def generate_evaluation_file(run_dir: Path, output_path: Optional[Path] = None) -> Path:
    """
    調整要求の解消性評価用ファイルを生成
    
    出力ファイル形式:
        scenario | constraints | adjustment_proposal | resolved (empty) | notes (empty)
    """
    run_dir = Path(run_dir).resolve()
    
    # シンボリックリンクの場合は実体に解決
    if run_dir.is_symlink():
        run_dir = run_dir.resolve()
    
    if not run_dir.exists():
        raise FileNotFoundError(f"Run directory not found: {run_dir}")
    
    # combined_results_*.csvを探す
    combined_csvs = list(run_dir.glob("combined_results_*.csv"))
    if not combined_csvs:
        raise FileNotFoundError(f"No combined_results_*.csv found in {run_dir}")
    
    combined_csv = combined_csvs[0]
    
    # 出力ファイルパスの決定
    if output_path is None:
        # デフォルト: adjustment/resolution/evaluation/adjustment_resolution_evaluation.csv
        output_path = run_dir / "adjustment" / "resolution" / "evaluation" / "adjustment_resolution_evaluation.csv"
    else:
        output_path = Path(output_path)
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # 結果を読み込み
    combined_results = load_combined_results(combined_csv)
    
    if not combined_results:
        raise ValueError(f"No results found in {combined_csv}")
    
    # 評価ファイルを生成
    rows = []
    for result in combined_results:
        scenario_id = result.get('scenario_id', '')
        
        # applicable_constraintsから制約IDを取得
        applicable_constraints = result.get('applicable_constraints', '')
        constraints = parse_applicable_constraints(applicable_constraints)
        
        # adjustment_requestを取得
        adjustment_proposal = result.get('adjustment_request', '') or ''
        
        rows.append({
            'scenario': scenario_id,
            'constraints': constraints,
            'adjustment_proposal': adjustment_proposal,
            'resolved': '',  # 手動入力用
            'notes': ''  # 手動入力用
        })
    
    # CSVに出力
    with open(output_path, 'w', encoding='utf-8', newline='') as f:
        fieldnames = [
            'scenario',
            'constraints',
            'adjustment_proposal',
            'resolved',
            'notes'
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    
    print(f"✓ 評価ファイルを生成しました: {output_path}")
    print(f"  対象シナリオ数: {len(rows)}")
    print()
    print("次のステップ:")
    print("1. 生成されたCSVファイルを開く")
    print("2. 各行について、以下を確認:")
    print("   - constraints: このシナリオで設定されている制約ID (例: H1, S1, C1, C2, C3)")
    print("   - adjustment_proposal: システムが提案した調整要求")
    print("3. resolved 列に True/False を入力")
    print("   - True: 調整要求が制約を解消している")
    print("   - False: 調整要求が制約を解消していない")
    print("4. notes欄に判定理由を記入（任意）")
    print("5. ファイルを保存")
    print()
    print("その後、次のコマンドで評価指標を計算します:")
    print(f"  python3 evaluation/cli/calculate_adjustment_resolution_metrics.py --eval-file {output_path}")
    
    return output_path


def main():
    parser = argparse.ArgumentParser(
        description='調整要求の解消性評価用ファイルを生成'
    )
    parser.add_argument(
        '--run-dir',
        type=str,
        required=True,
        help='評価結果のあるフォルダ (例: evaluation/results/runs/latest)'
    )
    parser.add_argument(
        '--output',
        type=str,
        default=None,
        help='出力ファイルパス (デフォルト: {run-dir}/adjustment_resolution_evaluation.csv)'
    )
    
    args = parser.parse_args()
    
    try:
        output = generate_evaluation_file(
            run_dir=args.run_dir,
            output_path=args.output
        )
        print(f"\n✅ 完了")
    except Exception as e:
        print(f"❌ エラー: {e}")
        raise


if __name__ == '__main__':
    main()
