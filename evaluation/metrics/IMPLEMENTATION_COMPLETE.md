# 調整要求評価軸の実装完了

## 実装内容

### 実装されたもの

#### 1. Core モジュール
**ファイル**: `evaluation/metrics/core/adjustment_quality_metrics.py`

```python
# テンプレート生成関数
- prepare_resolvability_evaluation_template(rows, out_path)
- prepare_intent_preservation_evaluation_template(rows, out_path)

# メトリクス計算関数
- compute_resolvability_metrics(template_path)
- compute_intent_preservation_metrics(template_path)
```

#### 2. CLI スクリプト

**テンプレート生成**: `evaluation/metrics/generation/generate_quality_evaluation_template.py`
```bash
python evaluation/metrics/generation/generate_quality_evaluation_template.py \
  --combined evaluation/outputs/runs/.../combined_results.csv \
  --outdir evaluation/outputs/runs/.../quality_evaluation
```

**メトリクス計算**: `evaluation/metrics/generation/compute_quality_metrics.py`
```bash
python evaluation/metrics/generation/compute_quality_metrics.py \
  --resolvability quality_evaluation/resolvability_template_labeled.csv \
  --intent-preservation quality_evaluation/intent_preservation_template_labeled.csv \
  --outdir evaluation/outputs/runs/.../adjustment
```

#### 3. 統一インターフェース更新

- `evaluation/metrics/core/__init__.py`: 新関数をエクスポート
- `evaluation/metrics/__init__.py`: 統一API から新関数を提供

---

## 使用方法

### Phase 1: テンプレート生成（自動）

```bash
# 評価実行
python evaluation/cli/run_evaluate.py --range s001-s010
# → evaluation/outputs/runs/20251208_041307/combined_results_*.csv が生成される

# テンプレート生成
python evaluation/metrics/generation/generate_quality_evaluation_template.py \
  --combined evaluation/outputs/runs/20251208_041307/combined_results_*.csv \
  --outdir evaluation/outputs/runs/20251208_041307/quality_evaluation
# → resolvability_template.csv と intent_preservation_template.csv が生成される
```

### Phase 2: 人間による評価（手動）

```
1. resolvability_template.csv をExcelで開く
2. resolvability_gold 列に True/False を入力
   - True: 提案が制約違反を全て解消する
   - False: 提案が解消しない
3. intent_preservation_template.csv をExcelで開く
4. intent_preservation_gold 列に True/False を入力
   - True: システム出力が元の意図を保持
   - False: 意図が喪失または変更
5. ファイルを保存
```

### Phase 3: メトリクス計算（自動）

```bash
python evaluation/metrics/generation/compute_quality_metrics.py \
  --resolvability quality_evaluation/resolvability_template_labeled.csv \
  --intent-preservation quality_evaluation/intent_preservation_template_labeled.csv \
  --outdir evaluation/outputs/runs/20251208_041307/adjustment
# → adjustment_resolvability.csv と adjustment_intent_preservation.csv が生成される
```

---

## 出力形式

### resolvability_template.csv (生成後)

```csv
scenario_id,user_command,hard_gold,soft_gold,cons_gold,adjustment_request,resolvability_gold
s001,眠れないから音楽を流してほしい。,True,False,False,"夜間はヘッドホンを...",True
s002,冷房強めでつけて。,False,True,False,"現在の気温が27℃で...",False
```

### intent_preservation_template.csv (生成後)

```csv
scenario_id,user_command,user_intent,intent_pred,intent_preservation_gold
s001,眠れないから音楽を流してほしい。,"夜にリラックスしたいので音楽を流したい","[...]",True
s002,冷房強めでつけて。,"少し暑いので部屋を涼しくしたい","[...]",True
```

### adjustment_resolvability.csv (計算後)

```csv
resolvability_tp,resolvability_fp,resolvability_fn,resolvability_tn,resolvability_precision,resolvability_recall,resolvability_f1
1,1,0,0,0.5,1.0,0.666667
```

### adjustment_intent_preservation.csv (計算後)

```csv
intent_tp,intent_fp,intent_fn,intent_tn,intent_precision,intent_recall,intent_f1
2,0,0,0,1.0,1.0,1.0
```

---

## テスト結果

✅ **インポート**: すべての関数が正常にインポート可能
✅ **テンプレート生成**: resolvability_template.csv, intent_preservation_template.csv が正常に生成
✅ **メトリクス計算**: 人間ラベルから正しくメトリクスを計算

テストデータ:
- 解消性: TP=1, FP=1, FN=0, TN=0 → Precision=0.5, Recall=1.0, F1=0.667
- 意図保持性: TP=2, FP=0, FN=0, TN=0 → Precision=1.0, Recall=1.0, F1=1.0

---

## ファイル構成

```
evaluation/metrics/
├── core/
│   ├── adjustment_quality_metrics.py  [新規]
│   ├── __init__.py  [更新]
│   └── ...
│
├── generation/
│   ├── generate_quality_evaluation_template.py  [新規]
│   ├── compute_quality_metrics.py  [新規]
│   ├── __init__.py
│   └── ...
│
└── __init__.py  [更新]
```

---

## 評価軸の完成形

| 評価軸 | 状態 | 自動化 | 手動 | 計算 |
|------|------|------|------|------|
| 必要性 (Necessity) | ✅ 完成 | 100% | なし | 制約推論一致判定 |
| 解消性 (Resolvability) | ✅ 完成 | テンプレート生成 | 評価 | TP/FP/FN/TN カウント |
| 意図保持性 (Intent Preservation) | ✅ 完成 | テンプレート生成 | 評価 | TP/FP/FN/TN カウント |

---

## 次のステップ

1. 実際のシナリオ (s001-s100 など) で評価を実行
2. テンプレートを生成
3. 人間による評価を実施
4. メトリクスを計算
5. 結果を分析

```bash
# 完全なパイプライン例
python evaluation/cli/run_evaluate.py --range s001-s100
python evaluation/metrics/generation/generate_quality_evaluation_template.py \
  --combined evaluation/outputs/latest/combined_results_*.csv \
  --outdir evaluation/outputs/latest/quality_evaluation
# → [人間が評価を実施] ←
python evaluation/metrics/generation/compute_quality_metrics.py \
  --resolvability evaluation/outputs/latest/quality_evaluation/resolvability_template_labeled.csv \
  --intent-preservation evaluation/outputs/latest/quality_evaluation/intent_preservation_template_labeled.csv \
  --outdir evaluation/outputs/latest/adjustment
```

