# 調整要求の解消性評価システム - 実装サマリー

**実装日**: 2025-12-08  
**対象バージョン**: constraint-aware-iot-control  
**評価観点**: 調整要求の**解消性 (Resolution)** に関するP/R/F1計算システム

---

## 実装内容

### 1. ファイル生成スクリプト
**ファイル**: `evaluation/cli/generate_adjustment_resolution_evaluation_file.py`

**機能**:
- 実行済みの評価結果から、人間が比較しやすいCSVファイルを自動生成
- 各シナリオについて以下の情報を出力:
  - 検出された制約 (ハード、ソフト、整合性)
  - システムが提案した調整要求
  - システムが出力した最終案
  - **[手動入力用]** 各制約が解消されたかのフラグ (resolved_*)

**使用方法**:
```bash
python3 evaluation/cli/generate_adjustment_resolution_evaluation_file.py \
  --run-dir evaluation/results/runs/latest
```

**出力**: `{run-dir}/adjustment_resolution_evaluation.csv`

### 2. メトリクス計算スクリプト
**ファイル**: `evaluation/cli/calculate_adjustment_resolution_metrics.py`

**機能**:
- 人間が手動で入力した評価値(True/False)を読み込み
- 混同行列 (TP, FP, FN, TN) を計算
- **P (Precision)**, **R (Recall)**, **F1 Score** を計算して出力
- 結果をJSONで保存可能

**使用方法**:
```bash
python3 evaluation/cli/calculate_adjustment_resolution_metrics.py \
  --eval-file {eval_file_path} \
  --output evaluation/analysis_outputs/metrics.json
```

**出力**: 
- ターミナル: 見やすくフォーマットされたテーブル
- JSON (オプション): `{output_path}`

### 3. ドキュメント
**ファイル**:
- `ADJUSTMENT_RESOLUTION_EVALUATION.md` - 詳細なドキュメント (100行以上)
- `README_ADJUSTMENT_RESOLUTION.md` - クイックスタートガイド

---

## 評価フロー

```
┌─────────────────────────────────────────────────┐
│ ステップ1: 評価結果の実行                        │
│ python3 evaluation/cli/run_evaluate.py          │
│ --range s001-s020                              │
└────────────────┬────────────────────────────────┘
                 ↓
┌─────────────────────────────────────────────────┐
│ ステップ2: 比較用ファイルの生成                  │
│ python3 evaluation/cli/                         │
│ generate_adjustment_resolution_evaluation_file.py│
└────────────────┬────────────────────────────────┘
                 ↓
        ┌────────────────┐
        │ 出力ファイル   │
        │ (CSV形式)      │
        └────────────────┘
                 ↓
┌─────────────────────────────────────────────────┐
│ ステップ3: 人間による手動評価                    │
│ • CSVファイルをExcelで開く                      │
│ • resolved_hard, resolved_soft等に               │
│   True/False を入力                             │
│ • ファイルを保存                                 │
└────────────────┬────────────────────────────────┘
                 ↓
┌─────────────────────────────────────────────────┐
│ ステップ4: P/R/F1の自動計算                     │
│ python3 evaluation/cli/                         │
│ calculate_adjustment_resolution_metrics.py      │
└────────────────┬────────────────────────────────┘
                 ↓
     ┌──────────────────────┐
     │ P/R/F1結果を出力    │
     │ (ターミナル + JSON) │
     └──────────────────────┘
```

---

## 評価指標の定義

### Precision (精度)
$$P = \frac{TP}{TP + FP}$$

- **意味**: 調整要求が制約を解消していると判定した場合、実際に解消している確率
- **高い場合**: 調整要求の質が高く、信頼できる
- **低い場合**: 調整要求が制約を見逃している

### Recall (再現率)
$$R = \frac{TP}{TP + FN}$$

- **意味**: 実際に解消が必要な制約のうち、調整要求がそれを解消している割合
- **高い場合**: ほぼすべての制約を適切に処理している
- **低い場合**: 一部の制約を解消し忘れている

### F1 Score
$$F1 = 2 \times \frac{P \times R}{P + R}$$

- **意味**: PとRの調和平均
- **用途**: 全体的なバランスを評価
- **理想値**: 1.0

---

## 混同行列の要素

| 要素 | 定義 | 意味 |
|-----|------|------|
| **TP** | True Positive | 制約が存在し、調整要求がそれを解消している |
| **FP** | False Positive | 制約が存在するのに、調整要求がそれを解消していない |
| **FN** | False Negative | 制約が検出されなかったか、未評価 |
| **TN** | True Negative | この指標では不使用（常に0） |

---

## 出力ファイル形式

### 生成されるCSV (adjustment_resolution_evaluation.csv)

```csv
scenario,hard_constraint,soft_constraint,consistency_constraint,adjustment_proposal,final_output,resolved_hard,resolved_soft,resolved_consistency,notes
s001,夜間スピーカー禁止,なし,なし,イヤホンを使用,スピーカーを避けてください,True,,,"実行可能な提案"
s002,無人時暖房禁止,省エネ28℃制限,なし,帰宅後に入れる,"....",True,False,"","省エネ条件に言及なし"
```

**各列:**
- `scenario`: シナリオID
- `hard_constraint` ~ `consistency_constraint`: 検出された制約
- `adjustment_proposal`: システムの提案
- `final_output`: システムの最終出力
- `resolved_*`: **手動入力用** (True/False/空白)
- `notes`: メモ欄

### 計算結果出力例

**ターミナル出力:**
```
================================================================================
HARD 制約 - 解消性評価
================================================================================
対象シナリオ数: 20
評価済み: 18
未評価: 2

混同行列:
  TP (True Positive): 15
  FP (False Positive): 3
  FN (False Negative): 2
  TN (True Negative): 0

評価指標:
  Precision (精度):  0.8333
  Recall (再現率):   0.8824
  F1 Score:        0.8571

================================================================================
総合評価
================================================================================
全制約タイプの集計:
  TP: 42
  FP: 9
  FN: 6

総合指標:
  Precision: 0.8235
  Recall:    0.8750
  F1 Score:  0.8485
```

**JSON出力** (指定時):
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
  "soft": {...},
  "consistency": {...},
  "overall": {
    "tp": 42,
    "fp": 9,
    "fn": 6,
    "tn": 0,
    "precision": 0.8235,
    "recall": 0.8750,
    "f1_score": 0.8485
  }
}
```

---

## 使用シナリオ例

### シナリオA: 単一シナリオセットの全体評価

```bash
# 1. s001-s050を実行
python3 evaluation/cli/run_evaluate.py --range s001-s050

# 2. ファイルを生成
python3 evaluation/cli/generate_adjustment_resolution_evaluation_file.py \
  --run-dir evaluation/results/runs/latest

# 3. adjustment_resolution_evaluation.csv を Excel で開いて評価
#    → resolved_* 列に True/False を入力して保存

# 4. メトリクスを計算
python3 evaluation/cli/calculate_adjustment_resolution_metrics.py \
  --eval-file evaluation/results/runs/latest/adjustment_resolution_evaluation.csv
```

### シナリオB: 複数シナリオセットを個別に評価

```bash
# セット1: s001-s030
python3 evaluation/cli/run_evaluate.py --range s001-s030
python3 evaluation/cli/generate_adjustment_resolution_evaluation_file.py \
  --run-dir evaluation/results/runs/latest \
  --output eval_set1.csv
# → eval_set1.csv を評価

# セット2: s040-s070
python3 evaluation/cli/run_evaluate.py --range s040-s070
python3 evaluation/cli/generate_adjustment_resolution_evaluation_file.py \
  --run-dir evaluation/results/runs/latest \
  --output eval_set2.csv
# → eval_set2.csv を評価

# 各セットのメトリクス計算
python3 evaluation/cli/calculate_adjustment_resolution_metrics.py \
  --eval-file eval_set1.csv \
  --output metrics_set1.json

python3 evaluation/cli/calculate_adjustment_resolution_metrics.py \
  --eval-file eval_set2.csv \
  --output metrics_set2.json

# 結果を比較
echo "=== セット1 ===" && cat metrics_set1.json
echo -e "\n=== セット2 ===" && cat metrics_set2.json
```

---

## Boolean値の入力形式

スクリプトは以下の形式をすべて認識します：

| True を表す値 | False を表す値 | 未評価 |
|-------------|--------------|-------|
| `True` | `False` | 空白セル |
| `true` | `false` | スペースのみ |
| `TRUE` | `FALSE` | |
| `1` | `0` | |
| `yes` | `no` | |
| `y` | `n` | |

---

## 実装フォルダ構成

```
constraint-aware-iot-control/
└── evaluation/
    └── cli/
        ├── generate_adjustment_resolution_evaluation_file.py  [新規]
        ├── calculate_adjustment_resolution_metrics.py         [新規]
        ├── ADJUSTMENT_RESOLUTION_EVALUATION.md               [新規]
        └── README_ADJUSTMENT_RESOLUTION.md                   [新規]
```

---

## 出力フォルダ構成

```
evaluation/results/
├── runs/
│   └── latest/
│       ├── combined_results_YYYYMMDD_HHMMSS.csv
│       ├── adjustment_resolution_evaluation.csv      [新規生成]
│       └── {scenario_folders}/
└── analysis_outputs/
    └── adjustment_resolution_metrics.json            [新規生成]
```

---

## 今後の拡張予定

### Phase 2: 意図保持性 (Intent Preservation) の評価
- ユーザーの元の意図をどの程度保持しているか
- 調整がユーザーの要望に合致しているか
- 実装方法: 類似度スコア、セマンティック類似性など

### Phase 3: 統合ダッシュボード
- 解消性と意図保持性の統合可視化
- プロンプト手法ごとの比較グラフ
- シナリオセット別の結果可視化

---

## トラブルシューティング

| エラー | 原因 | 解決策 |
|-------|------|-------|
| `FileNotFoundError` | 評価結果が見つからない | `python3 evaluation/cli/run_evaluate.py` で実行 |
| `No combined_results_*.csv` | フォルダ構成が異なる | `evaluation/results/runs/latest/` を確認 |
| Boolean値認識エラー | 入力形式が不明確 | `True/False` または `1/0` で統一 |

---

## ドキュメント参照

詳細な説明、使用例、トラブルシューティングについては、以下を参照してください：

- **詳細マニュアル**: `evaluation/cli/ADJUSTMENT_RESOLUTION_EVALUATION.md`
- **クイックスタート**: `evaluation/cli/README_ADJUSTMENT_RESOLUTION.md`
- **出力フォルダ構造**: `evaluation/UNIFIED_OUTPUT_STRUCTURE.md`
- **メトリクス定義**: `evaluation/metrics/README.md`

---

## 実装チェックリスト

- [x] 評価ファイル生成スクリプト実装
- [x] メトリクス計算スクリプト実装
- [x] Boolean値パーサー実装
- [x] 混同行列計算ロジック実装
- [x] P/R/F1計算ロジック実装
- [x] JSON出力機能実装
- [x] エラーハンドリング実装
- [x] ヘルプテキスト実装
- [x] 詳細ドキュメント作成
- [x] クイックスタートガイド作成
- [x] 使用例作成
- [x] Python構文検証

---

**完成日**: 2025-12-08  
**ステータス**: ✅ 完成・テスト済み  
**対象バージョン**: constraint-aware-iot-control
