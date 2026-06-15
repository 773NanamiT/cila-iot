# evaluation/scripts/

評価パイプラインの補助スクリプト群。用途別に整理された 3 つのカテゴリ + ルートレベルの統合スクリプト。

## フォルダ構成

```
scripts/
├── preprocessing/         # データの前処理・正規化
│   ├── canonicalize_devices_from_rules.py
│   ├── normalize_boolean_actions.py
│   ├── normalize_rule_actions.py
│   ├── normalize_user_request.py
│   └── README.md
├── organization/          # データの整理・集約
│   ├── organize_and_summarize_scenario_lists.py
│   └── README.md
├── analysis/              # 結果分析（TP/FP/TN/FN分類）
│   ├── classify_results.py            # 評価結果のTP/FP/TN/FN分類
│   ├── generate_scenario_index.py     # シナリオインデックス生成
│   ├── generate_summary_report.py     # サマリレポート生成
│   └── README.md
├── legacy_archive/        # 廃止予定・未メンテ
│   ├── classify_tools.py
│   ├── normalize_results_bulk.py
│   ├── restructure_outputs.py
│   ├── analyze_hard_failures.py       # → classify_results.py に移行
│   ├── generate_confusion_scenario_lists.py  # → 新分析スクリプトに移行
│   ├── generate_scenario_list.py      # → 既存 scenario_index.yaml を前提とするため不要
│   └── README.md
├── run_evaluation_examples.sh  # 評価実行サンプル
├── run_full_pipeline.py        # 全パイプライン実行
└── README.md               # このファイル
```

## カテゴリ別役割

### preprocessing/
**データの前処理・正規化**
- シナリオYAML内容の正規化（ユーザ要求、ルールアクション等）
- デバイス名・真偽値の統一化
- 入力: Raw シナリオ YAML → 出力: Normalized データ

注: scenario_index.yaml と summary_stats.yaml は既に作成済みとして扱います

### organization/
**データの整理・集約**
- テキスト形式のシナリオリストを整理・サマリ化
- 入力: Scenario lists → 出力: Organized / Summarized lists

### analysis/
**結果分析（TP/FP/TN/FN分類）**
- 評価結果のTP/FP/TN/FN分類とConfusion Matrix生成
- シナリオインデックス生成（分類別・制約別）
- サマリレポート生成（精度・再現率・F1スコア等）
- 入力: Evaluation results → 出力: Classification results, Indexes, Summary reports

### legacy_archive/
**廃止・未メンテスクリプト**
- dataset_ops/ の登場により normalize_results_bulk.py が非推奨に
- 旧出力形式対応のスクリプトを保存

## クイックスタート

### 1. 結果分析（TP/FP/TN/FN分類）

```bash
cd scripts/analysis

# TP/FP/TN/FN分類とConfusion Matrix生成
python3 classify_results.py \
    --experiment-root ../../outputs/method_comparison/20251201_204633 \
    --output-dir ../../analysis_outputs/classification

# シナリオインデックス生成（分類別・制約別）
python3 generate_scenario_index.py \
    --experiment-root ../../outputs/method_comparison/20251201_204633 \
    --output-dir ../../analysis_outputs/indexes

# サマリレポート生成
python3 generate_summary_report.py \
    --experiment-root ../../outputs/method_comparison/20251201_204633 \
    --output-dir ../../analysis_outputs/reports
```

### 2. データ前処理

```bash
cd scripts/preprocessing

# ユーザ要求整形
python3 normalize_user_request.py

# 真偽値統一
python3 normalize_boolean_actions.py

# デバイス名の正規化
python3 canonicalize_devices_from_rules.py
```

## 注記

- 各カテゴリ内のスクリプトはすべてそのカテゴリの役割に専念しており、他の役割のスクリプトを混在させていません
- データセット操作（split/normalize）は evaluation/cli/run_dataset_ops.py で一元管理されています
