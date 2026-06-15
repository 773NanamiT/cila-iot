# evaluation/analysis/

評価結果の分析・集約機能を提供するライブラリモジュール群。
各サブモジュールは Python パッケージとしてインポート可能で、`evaluation/scripts/analysis/` の CLI スクリプトから利用されます。

## アーキテクチャ

```
analysis/                          # 分析ロジック（ライブラリ）
├── aggregation/                   # 結果集約
│   ├── aggregator_logic.py        # 集約処理の実装
│   ├── aggregator_methods.py      # メソッド別集約
│   └── aggregate_method_metrics.py # メトリクス集約
├── classification/                # TP/FP/TN/FN分類
│   ├── classifier.py              # 分類ロジック
│   └── confusion_matrix.py        # Confusion Matrix生成
├── filtering/                     # 結果フィルタリング
│   └── result_filter.py           # 分類・Gold標準別フィルタ
├── indexing/                      # シナリオインデックス生成
│   └── scenario_indexer.py        # インデックス作成・出力
└── reporting/                     # レポート生成
    └── summary_builder.py         # サマリ統計レポート

scripts/analysis/                  # CLI実行スクリプト
├── classify_results.py            # TP/FP/TN/FN分類実行
├── generate_scenario_index.py     # シナリオインデックス生成実行
└── generate_summary_report.py     # サマリレポート生成実行
```

## モジュール別役割

### aggregation/
評価結果の集約処理を提供。複数シナリオ・複数メソッドの結果を統合します。

**主要関数:**
- `run_aggregator_logic()` - 評価結果の集約メイン処理
- `run_aggregate()` - メソッド別評価結果の統合処理

**使用例:**
```python
from evaluation.analysis.aggregation import run_aggregator_logic

results = run_aggregator_logic(
    base_dir="outputs/standard_evaluation/method_a",
    constraint_types=["hard", "soft", "cons"]
)
```

### classification/
TP/FP/TN/FN分類とConfusion Matrix生成を提供。

**主要関数:**
- `classify_detection(gold, pred)` - 単一検出の分類（TP/FP/TN/FN）
- `classify_all_scenarios(csv_path)` - 全シナリオの分類実行
- `build_confusion_matrix(classification_results)` - Confusion Matrix生成
- `calculate_metrics_from_counts(tp, fp, tn, fn)` - 精度・再現率・F1計算

**使用例:**
```python
from evaluation.analysis.classification import classify_all_scenarios, build_confusion_matrix

# CSV から分類実行
results = classify_all_scenarios("outputs/method_a/combined_results.csv")

# Confusion Matrix 生成
matrix = build_confusion_matrix(results)
print(matrix["hard"])  # {'TP': 45, 'FP': 3, 'TN': 50, 'FN': 2}
```

### filtering/
分類結果や Gold 標準によるフィルタリング機能を提供。

**主要関数:**
- `filter_by_classification(results, classification)` - TP/FP/TN/FN 別フィルタ
- `filter_by_gold(results, has_violation)` - Gold 標準別フィルタ
- `filter_errors_only(results)` - 誤検出のみ抽出（FP + FN）

**使用例:**
```python
from evaluation.analysis.filtering import filter_by_classification, filter_errors_only

# FN（見逃し）のみ抽出
fn_scenarios = filter_by_classification(results, "FN")

# 誤検出のみ抽出
errors = filter_errors_only(results)
```

### indexing/
シナリオインデックス（分類別・制約別リスト）を生成。

**主要関数:**
- `create_master_index(classification_results)` - マスターインデックス生成
- `index_by_classification(classification_results)` - 分類別インデックス
- `write_scenario_list_csv(index, output_path)` - CSV出力

**使用例:**
```python
from evaluation.analysis.indexing import create_master_index, write_scenario_list_csv

# インデックス生成
index = create_master_index(classification_results)

# CSV 出力
write_scenario_list_csv(index, "outputs/indexes/scenario_index.csv")
```

### reporting/
サマリレポート（統計情報・メトリクス）を生成。

**主要関数:**
- `build_classification_summary(classification_results)` - 統計サマリ生成
- `format_summary_text(summary)` - テキスト形式でフォーマット
- `write_summary_csv(summary, output_path)` - CSV出力

**使用例:**
```python
from evaluation.analysis.reporting import build_classification_summary, format_summary_text

# サマリ生成
summary = build_classification_summary(classification_results)

# テキスト形式で出力
text = format_summary_text(summary)
print(text)
```

## scripts/analysis/ との関係

- `evaluation/analysis/` = **ライブラリ（再利用可能なロジック）**
- `evaluation/scripts/analysis/` = **CLI スクリプト（実行エントリポイント）**

scripts/analysis/ 配下のスクリプトは、evaluation/analysis/ モジュールをインポートして使用します:

```python
# scripts/analysis/classify_results.py の例
from evaluation.analysis.classification import classify_all_scenarios, build_confusion_matrix

results = classify_all_scenarios(csv_path)
matrix = build_confusion_matrix(results)
```

## 使用方法

### ライブラリとして利用（Python コード内）

```python
from evaluation.analysis.classification import classify_all_scenarios
from evaluation.analysis.indexing import create_master_index
from evaluation.analysis.reporting import build_classification_summary

# 分類実行
results = classify_all_scenarios("outputs/method_a/combined_results.csv")

# インデックス生成
index = create_master_index(results)

# サマリ生成
summary = build_classification_summary(results)
```

### CLI スクリプトとして利用（コマンドライン）

```bash
# TP/FP/TN/FN分類
python scripts/analysis/classify_results.py \
    --experiment-root outputs/method_comparison/20251201_204633 \
    --output-dir analysis_outputs/classification

# シナリオインデックス生成
python scripts/analysis/generate_scenario_index.py \
    --experiment-root outputs/method_comparison/20251201_204633 \
    --output-dir analysis_outputs/indexes

# サマリレポート生成
python scripts/analysis/generate_summary_report.py \
    --experiment-root outputs/method_comparison/20251201_204633 \
    --output-dir analysis_outputs/reports
```

## 設計原則

1. **分離**: ロジック（evaluation/analysis/）と実行（scripts/analysis/）を分離
2. **再利用性**: 各モジュールは独立して import 可能
3. **明確な責務**: 各サブモジュールは単一の責務を持つ
4. **テスタビリティ**: ロジックがライブラリ化されているため単体テスト容易

## 注記

- 旧 scripts/indexing/ は廃止され、scripts/legacy_archive/ に移動
- 旧 scripts/analysis/analyze_hard_failures.py も scripts/legacy_archive/ に移動
- 新しい分析機能は全て evaluation/analysis/ 配下に統一
