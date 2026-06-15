# evaluation/cli/

評価実験を実行するためのコマンドラインインターフェース（CLI）スクリプト群。

## フォルダ構成

```
cli/
├── __init__.py
├── run_evaluate.py              # 標準評価実行（メインスクリプト）
├── run_dataset_ops.py           # データセット操作（split/normalize）
├── ablation/                    # Ablation study評価
│   ├── run_ablation.py          # Ablation実行
│   ├── backends.py              # バックエンド設定
│   ├── hard_llm_client.py
│   ├── soft_llm_client.py
│   ├── consistency_llm_client.py
│   └── README.md
├── comparative/                 # 比較評価
│   ├── run_comparative_evaluation.py
│   ├── run_prompt_method_comparison.py
│   └── compare_prompt_methods.py
├── adjustment_resolution/       # Adjustment Resolution評価
│   ├── run_comparison.py
│   ├── generate_evaluation_file.py
│   └── calculate_metrics.py
├── adjustment_intent/           # Adjustment Intent Preservation評価
│   ├── run_comparison.py
│   ├── generate_evaluation_file.py
│   └── calculate_metrics.py
├── user_requests/               # User Requests評価
│   ├── run_evaluation.py
│   └── run_subset.py
└── docs/                        # ドキュメント
    ├── COMPLETE_GUIDE.md
    ├── ADJUSTMENT_RESOLUTION_EVALUATION.md
    └── ...
```

## 主要スクリプト

### 基本実行

#### run_evaluate.py
標準的な評価実行スクリプト。指定されたシナリオを実行し、結果を出力します。

```bash
# 単一シナリオ実行
python cli/run_evaluate.py --scenarios s001

# 範囲指定実行
python cli/run_evaluate.py --range s001-s010

# グループファイル指定
python cli/run_evaluate.py --group-file evaluation_scenarios/groups/basic.txt
```

#### run_dataset_ops.py
データセット操作スクリプト。シナリオの分割や結果の正規化を実行します。

```bash
# シナリオYAMLを個別フォルダに分割
python cli/run_dataset_ops.py split

# 結果CSVの正規化
python cli/run_dataset_ops.py normalize-csvs

# YAMLクォートの正規化
python cli/run_dataset_ops.py normalize-quotes
```

### Ablation Study（ablation/）

バックエンド設定の比較評価を実行します。

```bash
# 全4条件（A, B, C, D）を実行
python cli/ablation/run_ablation.py --range s001-s010

# 特定条件のみ実行
python cli/ablation/run_ablation.py --range s001-s010 --conditions A,D

# 条件の説明：
# A: hard=LLM, soft+cons=LLM（フル LLM）
# B: hard=SRC, soft+cons=LLM
# C: hard=LLM, soft+cons=SRC
# D: hard=SRC, soft+cons=SRC（フル SRC・ベースライン）
```

### 比較評価（comparative/）

複数のプロンプト手法を比較評価します。

```bash
# 総合比較評価
python cli/comparative/run_comparative_evaluation.py --range s001-s010

# 特定手法のみ比較
python cli/comparative/run_comparative_evaluation.py \
    --range s001-s010 \
    --methods cot,few_shot

# プロンプト手法比較
python cli/comparative/run_prompt_method_comparison.py --base-dir outputs/method_comparison/20251216_120000
```

### Adjustment Resolution評価（adjustment_resolution/）

調整要求の解決評価を実行します。

```bash
# 評価実行
python cli/adjustment_resolution/run_comparison.py \
    --range s001-s010 \
    --methods cot,few_shot

# 評価ファイル生成
python cli/adjustment_resolution/generate_evaluation_file.py \
    --input results.csv \
    --output evaluation.csv

# メトリクス計算
python cli/adjustment_resolution/calculate_metrics.py \
    --input evaluation.csv
```

### Adjustment Intent Preservation評価（adjustment_intent/）

調整意図の保持評価を実行します。

```bash
# 評価実行
python cli/adjustment_intent/run_comparison.py \
    --range s001-s010 \
    --methods cot,few_shot

# 評価ファイル生成
python cli/adjustment_intent/generate_evaluation_file.py \
    --input results.csv \
    --output evaluation.csv

# メトリクス計算
python cli/adjustment_intent/calculate_metrics.py \
    --input evaluation.csv
```

### User Requests評価（user_requests/）

ユーザリクエストベースの評価を実行します。

```bash
# 全ユーザリクエスト評価
python cli/user_requests/run_evaluation.py

# サブセット評価
python cli/user_requests/run_subset.py --subset-file subsets/test_set.txt
```

## 実行フロー

### 1. 基本評価フロー

```bash
# データセット準備
python cli/run_dataset_ops.py split

# 評価実行
python cli/run_evaluate.py --range s001-s010

# 結果正規化
python cli/run_dataset_ops.py normalize-csvs
```

### 2. 比較評価フロー

```bash
# 複数手法での評価実行
python cli/comparative/run_comparative_evaluation.py \
    --range s001-s010 \
    --methods cot,few_shot,zero_shot

# 結果分析
python scripts/analysis/classify_results.py \
    --source outputs/method_comparison/20251216_120000
```

### 3. 調整評価フロー

```bash
# Resolution評価
python cli/adjustment_resolution/run_comparison.py --range s001-s010

# Intent Preservation評価
python cli/adjustment_intent/run_comparison.py --range s001-s010
```

## 出力先

- **outputs/** - 標準評価結果
- **outputs/method_comparison/** - 比較評価結果
- **outputs/adjustment/** - 調整評価結果
- **outputs/user_requests/** - ユーザリクエスト評価結果
- **analysis_outputs/** - 分析結果

## 関連ドキュメント

詳細なガイドは [docs/](docs/) フォルダを参照してください：

- [COMPLETE_GUIDE.md](docs/COMPLETE_GUIDE.md) - 完全ガイド
- [ADJUSTMENT_RESOLUTION_EVALUATION.md](docs/ADJUSTMENT_RESOLUTION_EVALUATION.md) - Adjustment Resolution評価
- [MANUAL_EVALUATION_GUIDE.md](docs/MANUAL_EVALUATION_GUIDE.md) - 手動評価ガイド

## 注記

- 各サブフォルダ内のスクリプトは、機能グループごとに整理されています
- スクリプト名は簡潔化されています（旧：`run_adjustment_resolution_comparison.py` → 新：`adjustment_resolution/run_comparison.py`）
- すべてのスクリプトは `evaluation/` ルートから実行可能です
