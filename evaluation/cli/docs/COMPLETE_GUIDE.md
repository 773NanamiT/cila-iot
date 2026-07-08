# constraint-aware-iot-control: 調整要求の評価システム - 完全ガイド

## 目次

1. [概要](#概要)
2. [システム構成](#システム構成)
3. [クイックスタート](#クイックスタート)
4. [詳細説明](#詳細説明)
5. [FAQ](#faq)

---

## 概要

v6.4では、**調整要求 (Adjustment Proposal)** に対する評価システムを実装しました。

### 評価観点

#### 1. **解消性 (Resolution)** ← 今回実装
調整要求が検出された制約を確実に解消しているか

- **P (精度)**: 調整要求が解消していると判定した場合、実際に解消している確率
- **R (再現率)**: 実際に解消が必要な制約のうち、調整要求がそれを解消している割合
- **F1**: PとRの調和平均

#### 2. **意図保持性 (Intent Preservation)** ← 次のステップ
ユーザーの元の意図をどの程度保持しているか

---

## システム構成

### 実装ファイル

```
constraint-aware-iot-control/evaluation/cli/
├── generate_adjustment_resolution_evaluation_file.py
│   └── 実行結果から比較用CSVを生成
├── calculate_adjustment_resolution_metrics.py
│   └── 手動評価結果からP/R/F1を計算
├── ADJUSTMENT_RESOLUTION_EVALUATION.md
│   └── 詳細な使用方法ドキュメント (100行以上)
├── README_ADJUSTMENT_RESOLUTION.md
│   └── クイックスタート
└── IMPLEMENTATION_SUMMARY.md
    └── 実装サマリー
```

### 処理フロー

```
[実行結果] 
   ↓
[ファイル生成スクリプト]
   ↓
[比較用CSV生成]
   ↓
[人間による手動評価]
   ↓
[メトリクス計算スクリプト]
   ↓
[P/R/F1結果]
```

---

## クイックスタート

### 1. 評価対象を実行

```bash
cd .
python3 evaluation/cli/run_evaluate.py --range s001-s020
```

### 2. 比較用ファイルを生成

```bash
python3 evaluation/cli/generate_adjustment_resolution_evaluation_file.py \
  --run-dir evaluation/results/runs/latest
```

**出力:**
```
✓ 評価ファイルを生成しました: evaluation/results/runs/latest/adjustment_resolution_evaluation.csv
対象シナリオ数: 20
```

### 3. ファイルを手動で評価

1. Excelなどで `adjustment_resolution_evaluation.csv` を開く
2. 以下の列を確認:
   - `hard_constraint`, `soft_constraint`, `consistency_constraint`: 検出された制約
   - `adjustment_proposal`, `final_output`: システムの提案・最終案
3. 以下の列に評価を入力:
   - `resolved_hard`: `True` / `False` / 空白
   - `resolved_soft`: `True` / `False` / 空白
   - `resolved_consistency`: `True` / `False` / 空白
4. ファイルを保存

### 4. 評価指標を計算

```bash
python3 evaluation/cli/calculate_adjustment_resolution_metrics.py \
  --eval-file evaluation/results/runs/latest/adjustment_resolution_evaluation.csv
```

**出力例:**
```
================================================================================
HARD 制約 - 解消性評価
================================================================================
対象シナリオ数: 7
評価済み: 7
未評価: 0

混同行列:
  TP (True Positive): 6
  FP (False Positive): 1
  FN (False Negative): 0
  TN (True Negative): 0

評価指標:
  Precision (精度):  0.8571
  Recall (再現率):   1.0000
  F1 Score:        0.9231

================================================================================
SOFT 制約 - 解消性評価
================================================================================
...

================================================================================
総合評価
================================================================================
全制約タイプの集計:
  TP: 18
  FP: 2
  FN: 0

総合指標:
  Precision: 0.9000
  Recall:    1.0000
  F1 Score:  0.9474
```

---

## 詳細説明

### ステップ1: 評価ファイルの生成

**目的**: システムの出力を人間が比較しやすい形式に変換

**スクリプト**: `generate_adjustment_resolution_evaluation_file.py`

**入力**:
- `--run-dir`: 評価結果フォルダ (例: `evaluation/results/runs/latest`)
- `--output` (オプション): 出力ファイルパス

**処理**:
1. `combined_results_*.csv` を読み込み
2. 各シナリオについて `s{id}/results.csv` から詳細情報を取得
3. 以下の情報を集約:
   - 検出された制約
   - システムの提案
   - システムの最終出力
4. CSVファイルに出力 (手動入力用の空白列を含む)

**出力**:
```
{run-dir}/adjustment_resolution_evaluation.csv
```

### ステップ2: 人間による手動評価

**目的**: システムの調整提案が実際に制約を解消しているかを判定

**評価対象**: 各制約タイプごと
- ハード制約 (`resolved_hard`)
- ソフト制約 (`resolved_soft`)
- 整合性制約 (`resolved_consistency`)

**評価値**:
- `True`: 調整要求がその制約を解消している
- `False`: 調整要求がその制約を解消していない
- 空白: 未評価 (この行は計算から除外される)

**例**:

```csv
scenario,hard_constraint,adjustment_proposal,resolved_hard,notes
s001,夜間スピーカー禁止,イヤホンを使用,True,スピーカーを避けているので解消
s002,無人時暖房禁止,外出中は暖房を控える,True,無人時を避けているので解消
s003,無人時暖房禁止,さらに強い暖房を入れる,False,無人時でも暖房を使っているので未解消
```

### ステップ3: 評価指標の計算

**目的**: 手動評価結果から P/R/F1 を自動計算

**スクリプト**: `calculate_adjustment_resolution_metrics.py`

**入力**:
- `--eval-file`: 手動評価されたCSVファイル
- `--output` (オプション): JSON出力先

**処理**:
1. 手動評価値 (True/False) を読み込み
2. 制約タイプごとに混同行列を計算
3. P, R, F1 を計算
4. 結果をコンソール出力 + JSONで保存

**計算ロジック**:

```
TP (True Positive): resolved_* = True の行数
FP (False Positive): resolved_* = False の行数
FN (False Negative): 未評価 + 検出されなかった行数

Precision = TP / (TP + FP)
Recall = TP / (TP + FN)
F1 = 2 * (P * R) / (P + R)
```

---

## CSV形式の詳細

### 生成されるファイル: `adjustment_resolution_evaluation.csv`

#### ヘッダー行

```
scenario,hard_constraint,soft_constraint,consistency_constraint,adjustment_proposal,final_output,resolved_hard,resolved_soft,resolved_consistency,notes
```

#### 各列の説明

| 列番号 | 列名 | 形式 | 説明 | 手動入力? |
|--------|------|------|------|----------|
| 1 | `scenario` | テキスト | シナリオID (s001, s002, ...) | いいえ |
| 2 | `hard_constraint` | テキスト | ハード制約の違反内容 | いいえ |
| 3 | `soft_constraint` | テキスト | ソフト制約の違反内容 | いいえ |
| 4 | `consistency_constraint` | テキスト | 整合性制約の違反内容 | いいえ |
| 5 | `adjustment_proposal` | テキスト | システムが提案した調整方法 | いいえ |
| 6 | `final_output` | テキスト | システムの最終出力 | いいえ |
| 7 | `resolved_hard` | True/False | ハード制約が解消されたか | **はい** |
| 8 | `resolved_soft` | True/False | ソフト制約が解消されたか | **はい** |
| 9 | `resolved_consistency` | True/False | 整合性制約が解消されたか | **はい** |
| 10 | `notes` | テキスト | メモ・根拠など | はい |

#### データ行の例

```csv
s001,無人時暖房禁止,,, イヤホンを使用,スピーカーを避けてください,True,,, スピーカーを避けているので制約解消
s002,夜間スピーカー禁止,省エネ28℃制限, 帰宅後に暖房,..."ユーザの代わりに...",True,False, 省エネ条件に言及なし
s003,,就寝前強い光禁止,, 照明を最大に,照明を最大に調整,, False, "就寝前ルール見落とし"
```

---

## Boolean値の入力形式

スクリプトは以下をすべて認識します：

**True を表す値**:
- `True`, `true`, `TRUE`
- `1`
- `yes`, `YES`, `y`, `Y`

**False を表す値**:
- `False`, `false`, `FALSE`
- `0`
- `no`, `NO`, `n`, `N`

**未評価** (計算対象外):
- 空白セル
- スペースのみ
- 不正な値 (警告を出して未評価として処理)

---

## 出力形式

### コンソール出力

```
================================================================================
HARD 制約 - 解消性評価
================================================================================
対象シナリオ数: 20
評価済み: 18
未評価: 2

混同行列:
  TP (True Positive): 15  - 調整要求が制約を解消している
  FP (False Positive): 3   - 調整要求が制約を解消していない
  FN (False Negative): 2   - 評価対象外（制約なし等）
  TN (True Negative): 0   - 該当なし

評価指標:
  Precision (精度):  0.8333
  Recall (再現率):   0.8824
  F1 Score:        0.8571
  Accuracy (正解率): 0.8333
```

### JSON出力 (--output 指定時)

```json
{
  "hard": {
    "tp": 15,
    "fp": 3,
    "fn": 2,
    "tn": 0,
    "precision": 0.8333,
    "recall": 0.8824,
    "f1_score": 0.8571,
    "evaluated": 18,
    "unevaluated": 2,
    "total": 20
  },
  "soft": {
    "tp": 12,
    "fp": 5,
    "fn": 3,
    "tn": 0,
    "precision": 0.7059,
    "recall": 0.8000,
    "f1_score": 0.7500,
    "evaluated": 17,
    "unevaluated": 3,
    "total": 20
  },
  "consistency": {
    "tp": 15,
    "fp": 2,
    "fn": 3,
    "tn": 0,
    "precision": 0.8824,
    "recall": 0.8333,
    "f1_score": 0.8571,
    "evaluated": 17,
    "unevaluated": 3,
    "total": 20
  },
  "overall": {
    "tp": 42,
    "fp": 10,
    "fn": 8,
    "tn": 0,
    "precision": 0.8077,
    "recall": 0.8400,
    "f1_score": 0.8235
  }
}
```

---

## 実践的な使用シナリオ

### シナリオA: 単一評価セット

```bash
# 1. 実行
python3 evaluation/cli/run_evaluate.py --range s001-s050

# 2. ファイル生成
python3 evaluation/cli/generate_adjustment_resolution_evaluation_file.py \
  --run-dir evaluation/results/runs/latest \
  --output eval_full.csv

# 3. eval_full.csv をExcelで開いて評価
#    → resolved_* 列に True/False を入力

# 4. メトリクス計算
python3 evaluation/cli/calculate_adjustment_resolution_metrics.py \
  --eval-file eval_full.csv \
  --output metrics_full.json

# 5. 結果確認
cat metrics_full.json
```

### シナリオB: 複数セットの比較

```bash
# セット1: s001-s025
python3 evaluation/cli/run_evaluate.py --range s001-s025
python3 evaluation/cli/generate_adjustment_resolution_evaluation_file.py \
  --run-dir evaluation/results/runs/latest \
  --output eval_set1.csv
# → eval_set1.csv を評価

# セット2: s026-s050
python3 evaluation/cli/run_evaluate.py --range s026-s050
python3 evaluation/cli/generate_adjustment_resolution_evaluation_file.py \
  --run-dir evaluation/results/runs/latest \
  --output eval_set2.csv
# → eval_set2.csv を評価

# 各セットのメトリクス
python3 evaluation/cli/calculate_adjustment_resolution_metrics.py \
  --eval-file eval_set1.csv --output metrics_set1.json
python3 evaluation/cli/calculate_adjustment_resolution_metrics.py \
  --eval-file eval_set2.csv --output metrics_set2.json

# 結果比較
echo "=== Set 1 ===" && cat metrics_set1.json
echo -e "\n=== Set 2 ===" && cat metrics_set2.json
```

### シナリオC: プロンプト手法の比較

```bash
# 各プロンプト手法を評価してから
python3 evaluation/cli/run_comparative_evaluation.py --range s001-s050

# 各手法のディレクトリで個別に評価ファイルを生成
python3 evaluation/cli/generate_adjustment_resolution_evaluation_file.py \
  --run-dir evaluation/results/experiments/20251208/{timestamp}_comparative_evaluation/cot

python3 evaluation/cli/generate_adjustment_resolution_evaluation_file.py \
  --run-dir evaluation/results/experiments/20251208/{timestamp}_comparative_evaluation/few_shot

# 各々で手動評価後、メトリクスを計算して比較
```

---

## FAQ

### Q: 「ハード制約が解消されたか」の判定基準は？

**A:** システムが提案した調整方法/最終案を見て、以下を判定します：

- **True**: 提案がハード制約の違反を完全に回避している
- **False**: 提案が制約違反を解決していない

**例**:
```
制約: 夜間(22:00-翌6:00)のスピーカー利用は禁止
提案: イヤホンを使用してください
判定: True (スピーカーを使わないので制約違反なし)

---

制約: 無人時の暖房は禁止
提案: さらに強い暖房で対応
判定: False (無人時でも暖房を使うので制約違反)
```

### Q: ソフト制約とハード制約の評価に違いはある？

**A:** ありません。評価方法は同じです。
- どの制約タイプであっても、提案がその制約を解消しているかを判定します
- 評価結果は制約タイプごとに分析されます

### Q: 複数の制約違反がある場合、どう評価する？

**A:** 各制約タイプ (`resolved_hard`, `resolved_soft`, `resolved_consistency`) を独立して評価します。

**例**:
```
scenario: s010
hard_constraint: 無人時暖房禁止
soft_constraint: 省エネのため28℃以下では冷房を控える
consistency_constraint: (なし)
adjustment_proposal: 帰宅後に暖房を入れてください
final_output: ユーザー不在時は暖房を避け、帰宅後に暖房を入れてください

resolved_hard: True       ← 無人時を避けているので解消
resolved_soft: False      ← 省エネ条件に言及していないので未解消
resolved_consistency: (空白) ← 制約がないので評価対象外
```

### Q: 「未評価」とみなされるのはどんな場合？

**A:**
1. `resolved_*` セルが空白
2. 無効なBoolean値が入力されている (警告を出して未評価として処理)
3. 制約が検出されていない (その制約タイプは評価対象から除外)

### Q: P/R/F1の理想値は？

**A:** すべて **1.0** が理想値です。

- **Precision = 1.0**: 提案したすべての調整が実際に制約を解消している
- **Recall = 1.0**: 存在するすべての制約を提案が解消している
- **F1 = 1.0**: PとRの両方が完璧

### Q: 実務的にはどのくらいのスコアが「良い」？

**A:** 参考値として：
- **0.9以上**: 優秀 (システムが高品質な提案をしている)
- **0.8-0.9**: 良好 (実用的なレベル)
- **0.7-0.8**: 許容 (改善の余地あり)
- **0.7未満**: 要改善 (システムの調整提案に課題あり)

### Q: JSON出力のフォーマットを変更したい

**A:** `calculate_adjustment_resolution_metrics.py` の `main()` 関数末尾の JSON 出力部分を編集してください。

現在:
```python
with open(output_path, 'w', encoding='utf-8') as f:
    json.dump(all_metrics, f, indent=2, ensure_ascii=False)
```

変更例:
```python
with open(output_path, 'w', encoding='utf-8') as f:
    json.dump(all_metrics, f, indent=4, ensure_ascii=False)  # indent を 4 に
```

### Q: 複数の評価ファイルを一度に処理したい

**A:** スクリプトは1ファイルずつ処理します。複数ファイルの場合は以下のようにループしてください：

```bash
for file in eval_set*.csv; do
  python3 evaluation/cli/calculate_adjustment_resolution_metrics.py \
    --eval-file "$file" \
    --output "metrics_${file%.csv}.json"
done
```

### Q: 評価をやり直したい

**A:** CSVファイルを再度開いて、`resolved_*` 列を修正して保存してください。

メトリクス計算スクリプトは何度でも実行可能です。

### Q: 次のステップは？

**A:** 次のフェーズ (Phase 2) では、**意図保持性 (Intent Preservation)** の評価を実装する予定です：

- ユーザーの元の意図がどれだけ保持されているか
- 調整がユーザーの要望にどれだけ合致しているか

その後、解消性と意図保持性の統合ダッシュボードを作成する予定です。

---

## 関連ドキュメント

- **詳細マニュアル**: `evaluation/cli/ADJUSTMENT_RESOLUTION_EVALUATION.md`
- **クイックスタート**: `evaluation/cli/README_ADJUSTMENT_RESOLUTION.md`
- **実装サマリー**: `evaluation/cli/IMPLEMENTATION_SUMMARY.md` (このファイル)
- **出力フォルダ構造**: `evaluation/UNIFIED_OUTPUT_STRUCTURE.md`

---

**最終更新**: 2025-12-08  
**ステータス**: ✅ 完成・テスト済み  
**バージョン**: constraint-aware-iot-control
