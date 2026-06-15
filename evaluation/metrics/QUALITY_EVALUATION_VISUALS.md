# 調整要求評価軸の実装方針 - ビジュアル説明

## 3つの評価軸の関係図

```
┌─────────────────────────────────────────────────────────────────┐
│              調整要求（Adjustment Request）の評価               │
└─────────────────────────────────────────────────────────────────┘
                                │
                ┌───────────────┼───────────────┐
                │               │               │
                ▼               ▼               ▼
           
    ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
    │ 必要性        │   │ 解消性        │   │ 意図保持性    │
    │(Necessity)   │   │(Resolvability)│   │(Intent Pres.)│
    └──────────────┘   └──────────────┘   └──────────────┘
         ✅ 実装済み      ⚠️ 新規計画      ⚠️ 新規計画
         自動評価         手動+自動        手動+自動

    例: 制約の               例: 提案が         例: ユーザが
    正確な検出              制約を             意図を
                            解消するか          失わないか
```

## ワークフロー

### Phase 1: 必要性の自動評価 ✅
```
combined_results.csv
    │
    ├─ hard_gold, hard_pred
    ├─ soft_gold, soft_pred
    └─ cons_gold, cons_pred
    │
    ▼
[自動] 制約推論が全て正しいか判定
    │
    ▼
adjustment.csv
├─ adjust_tp: 3つの制約が全て正しい (例: 1)
├─ adjust_fp: 正しくないのに提案あり (例: 0)
├─ adjust_fn: 正しくないのに提案なし (例: 2)
├─ adjust_tn: 全て正しくない (例: 0)
└─ metrics: precision, recall, f1
```

### Phase 2: 解消性の評価 ⚠️
```
combined_results.csv + gold.yaml
    │
    ├─ hard_gold, soft_gold, cons_gold (期待される違反)
    └─ adjustment_request (提案内容)
    │
    ▼
[自動] テンプレート生成
    │
    ▼
resolvability_template.csv
├─ scenario_id | hard_gold | adjustment_request | resolvability_gold [空]
│
│ 人間が評価 (手動)
│ ➤ 提案によって制約違反が全て解消されるか？
│   ✓ Yes (True) or ✗ No (False) を入力
│
▼
resolvability_template_labeled.csv
├─ scenario_id | hard_gold | adjustment_request | resolvability_gold [True/False]
│
[自動] メトリクス計算
    │
    ▼
adjustment_resolvability.csv
├─ resolvability_tp: 違反があり、解消される提案がある (例: 3)
├─ resolvability_fp: 違反があるが、解消しない提案 (例: 1)
├─ resolvability_fn: 違反があるが、提案がない (例: 1)
├─ resolvability_tn: 違反がない (例: 0)
└─ metrics: precision, recall, f1
```

### Phase 3: 意図保持性の評価 ⚠️
```
combined_results.csv + gold.yaml
    │
    ├─ user_intent (ゴール: ユーザの本来の意図)
    └─ intent_pred (システム出力: システムが生成/推定した意図)
    │
    ▼
[自動] テンプレート生成
    │
    ▼
intent_preservation_template.csv
├─ scenario_id | user_intent (gold) | intent_pred | intent_preservation_gold [空]
│
│ 人間が評価 (手動)
│ ➤ システム出力が元の意図を保持しているか？
│   ✓ Yes (True) or ✗ No (False) を入力
│
▼
intent_preservation_template_labeled.csv
├─ scenario_id | user_intent | intent_pred | intent_preservation_gold [True/False]
│
[自動] メトリクス計算
    │
    ▼
adjustment_intent_preservation.csv
├─ intent_tp: 元の意図を保持している (例: 85)
├─ intent_fp: 元の意図を失っている (例: 5)
├─ intent_fn: 意図を失うべきでない (例: 10)
├─ intent_tn: 意図不要な場合 (例: 0)
└─ metrics: precision, recall, f1
```

## 計算フォーミュラ

### Binary Classification Metrics

```
┌─────────┬──────────────────┬──────────────────┐
│         │ Pred = Positive  │ Pred = Negative  │
├─────────┼──────────────────┼──────────────────┤
│Gold=Pos │ TP (True Pos)    │ FN (False Neg)   │
│Gold=Neg │ FP (False Pos)   │ TN (True Neg)    │
└─────────┴──────────────────┴──────────────────┘

Precision = TP / (TP + FP)      ➤ 報告した正例中、実際に正である割合
Recall    = TP / (TP + FN)      ➤ 実際の正例中、検出できた割合
F1        = 2 × P × R / (P + R) ➤ Precision と Recall の調和平均
```

### 各評価軸での適用

**必要性 (Necessity)**
```
Gold: True  (常に評価対象)
Pred: (hard_gold == hard_pred) AND (soft_gold == soft_pred) AND (cons_gold == cons_pred)

TP: 3つ全て正しく検出
FP: 正しくないのに正しいと判定
FN: 正しいのに間違いと判定
TN: 常に 0 (Gold が常に True のため)
```

**解消性 (Resolvability)**
```
Gold: 人間が判定 (True: 解消される, False: 解消されない)
Pred: 提案あり (True) / 提案なし (False)

TP: 違反あり & 解消する提案がある & 人間が「解消」と判定
FP: 人間が「解消されない」と判定、または違反なし
FN: 違反あり & 提案がない、または人間が「解消されない」と判定
TN: 違反なし & 提案がない
```

**意図保持性 (Intent Preservation)**
```
Gold: 人間が判定 (True: 保持, False: 喪失/変更)
Pred: 意図出力あり (True) / なし (False)

TP: 意図を保持 & 出力がある & 人間が「保持」と判定
FP: 人間が「喪失」と判定、または意図不要時に出力あり
FN: 意図を保持すべき & 出力がない、または人間が「喪失」と判定
TN: 意図不要 & 出力なし
```

## データフロー図

```
┌──────────────────────┐
│ evaluation実行        │
│ (run_evaluate.py)    │
└──────┬───────────────┘
       │
       ▼
┌──────────────────────────────────┐
│ combined_results_*.csv 生成      │
│ + gold.yaml の情報              │
└──────┬───────────────────────────┘
       │
       ├─────────────────────────────────┐
       │                                 │
       ▼                                 ▼
┌────────────────────┐    ┌──────────────────────────┐
│ 必要性の自動計算   │    │ テンプレート生成         │
│ (Phase 1)          │    │ (Phase 2/3)             │
└────────┬───────────┘    └──────┬───────────────────┘
         │                       │
         ▼                       ├─────────────┬─────────────┐
┌──────────────┐                │             │
│ adjustment   │      ▼                       ▼
│   .csv       │   ┌──────────────────┐  ┌──────────────┐
│ (メトリクス)  │   │ resolvability    │  │ intent_pres  │
└──────────────┘   │ _template.csv    │  │ _template.csv│
                   └────────┬─────────┘  └──────┬───────┘
                            │                   │
                            │ (人間が評価)       │ (人間が評価)
                            │ ➤ True/False      │ ➤ True/False
                            │                   │
                            ▼                   ▼
                   ┌──────────────────┐  ┌──────────────┐
                   │ resolvability    │  │ intent_pres  │
                   │ _labeled.csv     │  │ _labeled.csv │
                   └────────┬─────────┘  └──────┬───────┘
                            │                   │
                            │ (自動計算)        │ (自動計算)
                            │                   │
                            ▼                   ▼
                   ┌──────────────────┐  ┌──────────────┐
                   │ adj_resolvability│  │ adj_intent   │
                   │   .csv           │  │ _preserv.csv │
                   │ (メトリクス)      │  │ (メトリクス)  │
                   └──────────────────┘  └──────────────┘
```

## 実装の段階

```
Week 1: 必要性 ✅
  ├─ detection_metrics.py
  ├─ adjustment_metrics.py (completeness)
  └─ metrics_factory.py

Week 2-3: 解消性と意図保持性の準備 ⚠️
  ├─ adjustment_quality_metrics.py
  │   ├─ prepare_resolvability_evaluation_template()
  │   └─ prepare_intent_preservation_evaluation_template()
  └─ generate_quality_evaluation_template.py (CLI)

Week 4: 人間による評価 ⚠️
  └─ (Excel/CSV で手動ラベル付け)

Week 5: 解消性と意図保持性のメトリクス計算 ⚠️
  ├─ compute_resolvability_metrics()
  ├─ compute_intent_preservation_metrics()
  └─ compute_quality_metrics.py (CLI)
```

