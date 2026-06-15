# generators/

テンプレート生成と手動評価結果の計算・集計ツール。

## 含まれるスクリプト・フォルダ

### テンプレート生成
- **intent_template.py** - 意図保持性評価テンプレートを生成
- **resolution_template.py** - 調整解消性評価テンプレートを生成

### 手動評価結果の計算・集計
- **adjustment_intent/** - 意図保持性の手動評価結果をまとめて計算
  - `run.py` - 全メソッド分の意図保持性メトリクスと比較CSVを生成

- **adjustment_resolution/** - 調整解消性評価結果をまとめて計算
  - `run.py` - 全メソッド分の解消性メトリクスと比較CSVを生成

## 実行フロー

1. `comparative_evaluation/run.py` で実験を実行
2. `intent_template.py` / `resolution_template.py` で評価テンプレートを自動生成
3. 人手で評価テンプレートに評価結果を記入（preserved / resolution 列）
4. `adjustment_intent/run.py` / `adjustment_resolution/run.py` で計算・集計

## 使用例

```bash
# 意図保持性評価の計算
python3 adjustment_intent/run.py --experiment-dir evaluation/results/comparative_evaluation/20251214/120000

# 調整解消性評価の計算
python3 adjustment_resolution/run.py --experiment-dir evaluation/results/comparative_evaluation/20251214/120000
```
