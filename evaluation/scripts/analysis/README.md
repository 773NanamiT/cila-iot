# analysis/

評価結果の二次分析スクリプト群。TP/FP/TN/FN分類、シナリオ索引生成、サマリレポート作成。

## 含まれるスクリプト

### 新規分析スクリプト（推奨）

- **classify_results.py** - TP/FP/TN/FN分類と混同行列生成
- **generate_scenario_index.py** - シナリオ索引とカタログ生成
- **generate_summary_report.py** - 統合サマリレポート生成

### レガシースクリプト

- **analyze_hard_failures.py** - ハード制約違反を分析（旧版）
- **build_index.py** - シナリオインデックスを生成（旧版）
- **visualize_index.py** - インデックスを可視化（旧版）

## 実行例

### 基本的な使い方

```bash
# 1. TP/FP/TN/FN分類と混同行列生成
python evaluation/scripts/analysis/classify_results.py \
    --source results/standard_evaluation/20251216_120000

# 2. シナリオ索引生成
python evaluation/scripts/analysis/generate_scenario_index.py \
    --source results/standard_evaluation/20251216_120000

# 3. サマリレポート生成
python evaluation/scripts/analysis/generate_summary_report.py \
    --source results/standard_evaluation/20251216_120000
```

### 出力先のカスタマイズ

```bash
# 出力先を明示的に指定
python evaluation/scripts/analysis/classify_results.py \
    --source results/ablation_evaluation/20251216_150000 \
    --output analysis_outputs/ablation_evaluation/20251216_150000
```

### combined_results.csv の明示的指定

```bash
# 特定のCSVファイルを指定
python evaluation/scripts/analysis/classify_results.py \
    --source results/standard_evaluation/20251216_120000 \
    --combined results/standard_evaluation/20251216_120000/combined_results_20251216_120030.csv
```

## 出力構造

```
analysis_outputs/
└── <experiment_type>/
    └── <timestamp>/
        ├── source_info.txt         # トレーサビリティ情報
        ├── classifications/        # TP/FP/TN/FN別シナリオリスト
        │   ├── hard_tp_scenarios.csv
        │   ├── hard_fp_scenarios.csv
        │   ├── hard_tn_scenarios.csv
        │   ├── hard_fn_scenarios.csv
        │   ├── soft_*.csv
        │   └── cons_*.csv
        ├── confusion_matrices/     # 混同行列
        │   ├── hard_matrix.csv
        │   ├── hard_matrix.txt
        │   ├── soft_matrix.csv
        │   └── cons_matrix.csv
        ├── indexes/                # シナリオ索引
        │   ├── all_scenarios.csv
        │   ├── by_gold_hard.csv
        │   └── by_classification_hard.csv
        └── summaries/              # サマリレポート
            ├── metrics_by_constraint.csv
            └── overall_summary.txt
```

## 使用するロジックモジュール

分析スクリプトは `evaluation/analysis/` 配下のモジュールを使用：

- `classification/` - TP/FP/TN/FN分類ロジック
- `filtering/` - 結果フィルタリング
- `indexing/` - シナリオ索引生成
- `reporting/` - レポート生成
