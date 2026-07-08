# constraint-aware-iot-control: 調整要求の評価システム

## 概要

v6.4では、出力された**調整要求**に対する2つの評価指標を新たに実装します：

### 1. **解消性 (Resolution)**
調整要求が検出された制約を確実に解消しているか

**評価フロー:**
```
実行結果 → 比較用ファイル生成 → 人間が手動評価 → P/R/F1計算
```

### 2. **意図保持性 (Intent Preservation)** [次のステップで実装予定]
調整要求がユーザーの元の意図をどの程度保持しているか

## システム構成

```
evaluation/cli/
├── generate_adjustment_resolution_evaluation_file.py  # 評価用ファイル生成
├── calculate_adjustment_resolution_metrics.py         # P/R/F1計算
├── ADJUSTMENT_RESOLUTION_EVALUATION.md                # 詳細ドキュメント
└── ...
```

## クイックスタート

### 1. 評価対象のシナリオを実行

```bash
cd .

# s001-s020を実行
python3 evaluation/cli/run_evaluate.py --range s001-s020
```

### 2. 比較用ファイルを生成

```bash
# 最新の実行結果を自動的に使用
python3 evaluation/cli/generate_adjustment_resolution_evaluation_file.py \
  --run-dir evaluation/results/runs/latest
```

**出力:**
```
✓ 評価ファイルを生成しました: evaluation/results/runs/latest/adjustment_resolution_evaluation.csv
  対象シナリオ数: 20

次のステップ:
1. 生成されたCSVファイルを開く
2. 各行について...
```

### 3. ファイルを手動で評価

生成されたCSVファイルをExcelなどで開き、以下の列を埋めます：

```csv
scenario,hard_constraint,soft_constraint,consistency_constraint,adjustment_proposal,final_output,resolved_hard,resolved_soft,resolved_consistency,notes
s001,制約内容...,...,...,提案内容...,...,True,False,True,"～の理由により..."
s002,制約内容...,...,...,提案内容...,...,True,True,False,"～と考える"
```

- `resolved_hard`: `True` / `False` / 空白
- `resolved_soft`: `True` / `False` / 空白  
- `resolved_consistency`: `True` / `False` / 空白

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
  TP (True Positive): 6  - 調整要求が制約を解消している
  FP (False Positive): 1  - 調整要求が制約を解消していない
  FN (False Negative): 0  - 評価対象外（制約なし等）
  TN (True Negative): 0

評価指標:
  Precision (精度):  0.8571
  Recall (再現率):   1.0000
  F1 Score:        0.9231
```

## ファイル形式詳細

### 生成されるCSVの構造

```
項目               | 説明
------------------|---------------------------------
scenario           | シナリオID (s001, s002, ...)
hard_constraint    | ハード制約の違反内容
soft_constraint    | ソフト制約の違反内容
consistency_constraint | 整合性制約の違反内容
adjustment_proposal | システムが提案した調整方法
final_output       | システムの最終出力
resolved_hard      | [手動入力] ハード制約が解消されたか
resolved_soft      | [手動入力] ソフト制約が解消されたか
resolved_consistency | [手動入力] 整合性制約が解消されたか
notes              | 任意のメモ
```

### 評価値の入力形式

以下の形式が認識されます：

**True を表す値:**
- `True`, `true`, `TRUE`
- `1`
- `yes`, `y`, `YES`, `Y`

**False を表す値:**
- `False`, `false`, `FALSE`
- `0`
- `no`, `n`, `NO`, `N`

**未評価:**
- 空白のセル
- スペースのみ

## 評価指標の定義

### Precision (精度)
$$P = \frac{TP}{TP + FP}$$

「調整要求が制約を解消している」と判定したケースのうち、実際に解消しているケースの割合

### Recall (再現率)
$$R = \frac{TP}{TP + FN}$$

実際に制約が存在するケースのうち、調整要求が制約を解消しているケースの割合

### F1 Score
$$F1 = 2 \times \frac{P \times R}{P + R}$$

PとRの調和平均。両者のバランスを評価

## 使用例

### 例1: s001-s050の全体評価

```bash
# 評価実行
python3 evaluation/cli/run_evaluate.py --range s001-s050

# ファイル生成
python3 evaluation/cli/generate_adjustment_resolution_evaluation_file.py \
  --run-dir evaluation/results/runs/latest \
  --output evaluation/analysis_outputs/eval_s001_s050.csv

# ファイルを手動で評価...

# メトリクス計算
python3 evaluation/cli/calculate_adjustment_resolution_metrics.py \
  --eval-file evaluation/analysis_outputs/eval_s001_s050.csv \
  --output evaluation/analysis_outputs/metrics_s001_s050.json

# 結果確認
cat evaluation/analysis_outputs/metrics_s001_s050.json
```

### 例2: シナリオセット別に評価

```bash
# セット1: s001-s020
python3 evaluation/cli/run_evaluate.py --range s001-s020
python3 evaluation/cli/generate_adjustment_resolution_evaluation_file.py \
  --run-dir evaluation/results/runs/latest \
  --output eval_set1.csv
# → eval_set1.csv を手動評価

# セット2: s040-s060
python3 evaluation/cli/run_evaluate.py --range s040-s060
python3 evaluation/cli/generate_adjustment_resolution_evaluation_file.py \
  --run-dir evaluation/results/runs/latest \
  --output eval_set2.csv
# → eval_set2.csv を手動評価

# 各セットのメトリクス計算
python3 evaluation/cli/calculate_adjustment_resolution_metrics.py --eval-file eval_set1.csv
python3 evaluation/cli/calculate_adjustment_resolution_metrics.py --eval-file eval_set2.csv
```

## トラブルシューティング

### Q: `FileNotFoundError: No combined_results_*.csv found`

**原因:** 評価実行がまだ完了していない

**解決策:** 
```bash
python3 evaluation/cli/run_evaluate.py --range s001-s010
```

### Q: 生成されたファイルが空である

**原因:** 評価結果にデータがない

**解決策:** 
- 評価フォルダを確認: `ls -la evaluation/results/runs/latest/`
- 各シナリオのフォルダが存在するか確認
- `combined_results_*.csv` が存在するか確認

### Q: Boolean値として認識されない

**原因:** 入力形式が異なる

**解決策:** 
- `True/False` (大文字/小文字どちらでも可)
- `1/0`
- `yes/no`
のいずれかで統一してください

### Q: 一部のシナリオが評価対象にならない

**原因:** そのシナリオで制約が検出されていない可能性

**確認方法:**
```bash
cat evaluation/results/runs/latest/{scenario_id}/results.csv
```

制約違反が記録されていない場合は、そのシナリオは対象外となります。

## 今後の拡張予定

### Phase 2: 意図保持性の評価 (Intent Preservation)
- ユーザーの元の意図がどれだけ保持されているか
- 調整がどの程度ユーザーの要望に合致しているか

### Phase 3: 統合評価ダッシュボード
- 解消性と意図保持性の統合可視化
- プロンプト手法ごとの比較

## 関連ドキュメント

- [詳細ドキュメント](./ADJUSTMENT_RESOLUTION_EVALUATION.md)
- [出力フォルダ構造](../UNIFIED_OUTPUT_STRUCTURE.md)
- [メトリクス定義](../metrics/README.md)

## 質問・バグ報告

実装内容について不明な点やバグを発見した場合は、以下をお知らせください：
- 実行したコマンド
- エラーメッセージ
- 期待した動作
- 実際の動作
