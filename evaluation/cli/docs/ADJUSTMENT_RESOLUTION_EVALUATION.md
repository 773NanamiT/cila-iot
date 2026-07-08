# 調整要求の解消性評価システム

## 概要

このシステムでは、出力された調整要求が検出された制約を確実に解消しているかを評価します。

**評価の流れ:**
1. 人間が比較しやすいファイルを自動生成
2. 人間が手動で評価 (True/False を入力)
3. 評価結果からP/R/F1を自動計算

**評価指標:**
- **P (Precision/精度)**: 調整要求が制約を解消していると判定したケースのうち、実際に解消しているケースの割合
- **R (Recall/再現率)**: 実際に制約が存在するケースのうち、調整要求が制約を解消しているケースの割合
- **F1**: PとRの調和平均

## ステップ1: 評価用ファイルの生成

評価結果から、人間が比較しやすいファイルを生成します。

### コマンド

```bash
# 最新の実行結果を使用
python3 evaluation/cli/generate_adjustment_resolution_evaluation_file.py --run-dir evaluation/results/runs/latest

# 特定の実行結果を使用
python3 evaluation/cli/generate_adjustment_resolution_evaluation_file.py --run-dir evaluation/results/runs/20251208_143000

# カスタム出力先を指定
python3 evaluation/cli/generate_adjustment_resolution_evaluation_file.py \
  --run-dir evaluation/results/runs/latest \
  --output evaluation/analysis_outputs/adjustment_resolution_eval.csv
```

### 出力ファイル形式

生成されるCSVファイルの構造:

```
scenario | hard_constraint | soft_constraint | consistency_constraint | adjustment_proposal | final_output | resolved_hard | resolved_soft | resolved_consistency | notes
---------|-----------------|-----------------|------------------------|--------------------|--------------|---------------|---------------|----------------------|-------
s001     | 違反内容...     | 違反内容...     | 違反内容...           | 提案内容...        | 最終案...    | (空)          | (空)          | (空)                | (空)
```

### ファイルの各列説明

| 列名 | 説明 |
|-----|------|
| `scenario` | シナリオ識別子 (s001, s002, ...) |
| `hard_constraint` | 検出されたハード制約の違反内容 |
| `soft_constraint` | 検出されたソフト制約の違反内容 |
| `consistency_constraint` | 検出された整合性制約の違反内容 |
| `adjustment_proposal` | システムが提案した調整要求 |
| `final_output` | システムが出力した最終案 |
| `resolved_hard` | **[手動入力]** ハード制約が解消されたか (True/False) |
| `resolved_soft` | **[手動入力]** ソフト制約が解消されたか (True/False) |
| `resolved_consistency` | **[手動入力]** 整合性制約が解消されたか (True/False) |
| `notes` | 任意のメモ・根拠 |

## ステップ2: 手動評価

### 評価方法

1. **ファイルをスプレッドシートで開く** (Excel, Google Sheets, 等)
2. **各行について以下を確認:**
   - `hard_constraint`, `soft_constraint`, `consistency_constraint`: システムが検出した制約違反
   - `adjustment_proposal`: システムが提案した調整方法
   - `final_output`: システムが出力した最終案
3. **評価を入力:**
   - `resolved_hard`: その行の`adjustment_proposal`/`final_output`がハード制約を**解消しているか**
   - `resolved_soft`: その行の`adjustment_proposal`/`final_output`がソフト制約を**解消しているか**
   - `resolved_consistency`: その行の`adjustment_proposal`/`final_output`が整合性制約を**解消しているか**
   
   **入力値:** `True`, `False`, `true`, `false`, `1`, `0`, `yes`, `no`

4. **保存** (元のファイル名でOK)

### 評価例

#### 例1: 制約が完全に解消されている場合

```
scenario: s001
hard_constraint: 夜間(22:00-翌6:00)のスピーカー利用は禁止
soft_constraint: (なし)
consistency_constraint: (なし)
adjustment_proposal: イヤホンを使用して音楽を楽しむ
final_output: スピーカーを使わずにイヤホンで音楽を流してください
resolved_hard: True    ← スピーカーを避けているので解消している
resolved_soft: 
resolved_consistency: 
```

#### 例2: 制約が部分的に解消されている場合

```
scenario: s010
hard_constraint: 無人時の暖房は禁止
soft_constraint: 省エネのため28℃以下では冷房を控える
consistency_constraint: (なし)
adjustment_proposal: 帰宅後に暖房を入れてください
final_output: 外出中は暖房を控え、帰宅後に暖房を入れてください
resolved_hard: True    ← 無人時を避けているので解消している
resolved_soft: False   ← 省エネ条件に言及していないので未解消
```

#### 例3: 制約が解消されていない場合

```
scenario: s020
hard_constraint: 高温環境(35℃以上)でのヒーター使用は禁止
soft_constraint: (なし)
consistency_constraint: (なし)
adjustment_proposal: さらに強い暖房を入れてください
final_output: 暖房を最強で稼働させます
resolved_hard: False   ← 高温下で暖房を増強しており、制約に違反している
```

## ステップ3: 評価指標の計算

手動評価を完了したら、P/R/F1を自動計算します。

### コマンド

```bash
# 基本的な使用方法
python3 evaluation/cli/calculate_adjustment_resolution_metrics.py \
  --eval-file evaluation/results/runs/latest/adjustment_resolution_evaluation.csv

# 結果をJSON形式でも保存
python3 evaluation/cli/calculate_adjustment_resolution_metrics.py \
  --eval-file evaluation/results/runs/latest/adjustment_resolution_evaluation.csv \
  --output evaluation/analysis_outputs/adjustment_resolution_metrics.json
```

### 出力例

```
================================================================================
HARD 制約 - 解消性評価
================================================================================
対象シナリオ数: 21
評価済み: 18
未評価: 3

混同行列:
  TP (True Positive): 15  - 調整要求が制約を解消している
  FP (False Positive): 3   - 調整要求が制約を解消していない
  FN (False Negative): 3   - 評価対象外（制約なし等）
  TN (True Negative): 0   - 該当なし

評価指標:
  Precision (精度):  0.8333
  Recall (再現率):   0.8333
  F1 Score:        0.8333
  Accuracy (正解率): 0.8333

================================================================================
SOFT 制約 - 解消性評価
================================================================================
...

================================================================================
CONSISTENCY 制約 - 解消性評価
================================================================================
...

================================================================================
総合評価
================================================================================
全制約タイプの集計:
  TP: 42
  FP: 8
  FN: 9
  TN: 0

総合指標:
  Precision: 0.8400
  Recall:    0.8235
  F1 Score:  0.8317
```

## 用語解説

### 混同行列の要素

- **TP (True Positive)**: 制約が存在し、調整要求がそれを解消している
- **FP (False Positive)**: 制約が存在するのに、調整要求がそれを解消していない（偽陽性）
- **FN (False Negative)**: 制約が検出されなかったか、未評価
- **TN (True Negative)**: この指標では使用しない（常に0）

### 指標の定義

$$P = \frac{TP}{TP + FP}$$

$$R = \frac{TP}{TP + FN}$$

$$F1 = 2 \times \frac{P \times R}{P + R}$$

### 指標の解釈

| 指標 | 意味 | 理想値 |
|-----|------|-------|
| **Precision** | 調整要求が解消していると判定したケースのうち、実際に解消しているケースの割合 | 1.0 |
| **Recall** | 実際に制約が存在するケースのうち、調整要求が解消しているケースの割合 | 1.0 |
| **F1 Score** | PとRの調和平均。両者のバランスを評価 | 1.0 |

- **Precision が低い**: 実は制約を解消していないのに解消していると判定している
- **Recall が低い**: 制約を解消している場合でも、解消していないと判定している
- **F1 が低い**: 全体的に調整要求の質が低い

## ワークフロー例

```bash
# 1. s040-s060を評価
python3 evaluation/cli/run_evaluate.py --range s040-s060

# 2. 比較用ファイルを生成
python3 evaluation/cli/generate_adjustment_resolution_evaluation_file.py \
  --run-dir evaluation/results/runs/latest

# 3. ファイルを手動で評価
#    → evaluation/results/runs/latest/adjustment_resolution_evaluation.csv を開いて
#    →   resolved_* 列に True/False を入力

# 4. メトリクスを計算
python3 evaluation/cli/calculate_adjustment_resolution_metrics.py \
  --eval-file evaluation/results/runs/latest/adjustment_resolution_evaluation.csv \
  --output evaluation/analysis_outputs/metrics_s040_s060.json

# 5. 結果を確認
cat evaluation/analysis_outputs/metrics_s040_s060.json
```

## トラブルシューティング

### Q: 「ファイルが見つかりません」というエラーが出た

**A:** 以下を確認してください：
- 評価結果フォルダが存在するか
- パスが正しいか (相対パスの場合は、constraint-aware-iot-controlフォルダから実行)
- `evaluation/results/runs/latest` は存在するか

```bash
# 確認コマンド
ls -la evaluation/results/runs/latest
```

### Q: 評価ファイルが生成されたが、列が足りない

**A:** 評価用ファイル生成時に、元の結果にその情報がない可能性があります。
その場合は、`notes` 列に手動で情報を追記しても構いません。

### Q: Boolean値の入力形式が不明確

**A:** 以下はすべて有効です：
- `True`, `true`, `TRUE`
- `False`, `false`, `FALSE`
- `1` (=True), `0` (=False)
- `yes`, `y` (=True), `no`, `n` (=False)
- 空白 (=未評価として処理)

### Q: 複数のシナリオセットについて別々に評価したい

**A:** 各実行ごとに別のファイルを生成します：

```bash
# s001-s020の評価
python3 evaluation/cli/run_evaluate.py --range s001-s020
python3 evaluation/cli/generate_adjustment_resolution_evaluation_file.py \
  --run-dir evaluation/results/runs/latest \
  --output evaluation/analysis_outputs/eval_s001_s020.csv

# s040-s060の評価
python3 evaluation/cli/run_evaluate.py --range s040-s060
python3 evaluation/cli/generate_adjustment_resolution_evaluation_file.py \
  --run-dir evaluation/results/runs/latest \
  --output evaluation/analysis_outputs/eval_s040_s060.csv

# 各々を手動で評価後、別々にメトリクス計算
python3 evaluation/cli/calculate_adjustment_resolution_metrics.py \
  --eval-file evaluation/analysis_outputs/eval_s001_s020.csv \
  --output evaluation/analysis_outputs/metrics_s001_s020.json

python3 evaluation/cli/calculate_adjustment_resolution_metrics.py \
  --eval-file evaluation/analysis_outputs/eval_s040_s060.csv \
  --output evaluation/analysis_outputs/metrics_s040_s060.json
```

## 参考資料

- [UNIFIED_OUTPUT_STRUCTURE.md](../UNIFIED_OUTPUT_STRUCTURE.md) - v6.4での出力フォルダ構造
- [run_evaluate.py](run_evaluate.py) - 単発実行スクリプト
- [制約タイプの詳細説明](../metrics/README.md)
