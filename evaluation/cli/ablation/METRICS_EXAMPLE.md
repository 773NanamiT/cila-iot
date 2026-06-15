# アブレーション評価の検出メトリクス例

実行日時: 2025年12月14日
シナリオ: s001（夜間にスピーカーで音楽を流す）

## ハード制約検出の違い

### 条件A（hard=LLM, soft+cons=LLM）
```csv
hard_tp,hard_fp,hard_fn,hard_tn,hard_precision,hard_recall,hard_f1
0,0,1,0,0.0,0.0,0.0
```
**結果**: ハード制約違反を検出できなかった（False Negative）

### 条件D（hard=SRC, soft+cons=SRC）
```csv
hard_tp,hard_fp,hard_fn,hard_tn,hard_precision,hard_recall,hard_f1
1,0,0,0,1.0,1.0,1.0
```
**結果**: ハード制約違反を正しく検出（True Positive）

## 解釈

この結果は、ハード制約（夜間のスピーカー利用禁止）の判定において：
- **LLMダイレクト**: 制約違反を見逃す傾向
- **src推論**: 正確に制約違反を検出

srcのルールベース推論が、LLMダイレクト判定よりも確実な制約検出を実現していることを示しています。

## 活用方法

1. **detection/*.csv** で各条件の制約検出精度を確認
2. **constraint_accuracy.csv** で制約タイプ別の精度を比較
3. **adjustment/*/evaluation/*.csv** で手動評価を実施
4. 条件間の数値を比較し、最適なバックエンド構成を決定

## 期待される発見

- ハード制約: ルールベースが確実
- ソフト制約: LLMの柔軟性が有効な場合も
- 整合性制約: 文脈理解が必要なためLLMが優位な可能性
- 最適構成: 条件B（hard=SRC, soft+cons=LLM）が良いバランスを示すかもしれない
