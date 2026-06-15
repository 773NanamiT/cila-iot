# 調整要求評価軸の実装方針

## 3つの評価軸と現状

### 1. 必要性 (Completeness/Necessity) ✅ 実装済み
**概要**: システムが制約違反を正しく検出し、調整が必要な場面を認識できるか

**評価ロジック** (自動):
- Gold: すべてのシナリオで True（全シナリオで調整の必要性を評価）
- Pred: `(hard_gold == hard_pred) AND (soft_gold == soft_pred) AND (cons_gold == cons_pred)`
  - 3つの制約推論が全て正しい場合のみ True
- **評価対象**: 制約推論の正確性

**出力メトリクス**: `adjustment.csv`
- adjust_tp, adjust_fp, adjust_fn, adjust_tn
- adjust_precision, adjust_recall, adjust_f1

---

### 2. 解消性 (Resolvability/Effectiveness) ⚠️ 新規実装
**概要**: 提案された調整内容が、検出された制約違反を適切に解消しているか

**評価対象データ**:
```
Gold側:
- gold.yaml の ViolatedConstraints で指定された制約
- gold.yaml の resolved で期待される解決状態
  例: resolved: { "hard": false, "soft": false, "consistency": false }

Pred側（出力結果）:
- adjustment_request: システムが出力した調整提案
- hard_pred, soft_pred, cons_pred: システムが検出した制約違反
```

**人間による評価部分**:
1. 提案された `adjustment_request` の内容を読む
2. その提案によって、検出された制約違反が **すべて** 解消されるか判断
3. ✓ (解消される) or ✗ (解消されない) を手動でラベル付け

**自動計算部分**:
- 手動ラベルとシステムの出力（adjustment_request の有無など）から
  - TP: 解消すべき違反があり、適切な提案がある & 人間が「解消」と判定
  - FP: 解消不要なのに提案がある、または提案があるが「非解消」と判定
  - FN: 解消すべき違反があるのに提案がない、または提案が「非解消」と判定
  - TN: 解消不要 & 提案がない

**データ構造**:
```
resolvability_results.csv に追加
- scenario_id, user_command, user_intent
- hard_gold, soft_gold, cons_gold (検出すべき制約)
- adjustment_request (提案内容)
- resolvability_gold (人間判定: 解消されるか) [True/False]
- resolvability_pred (システム側の判定: 提案があるか) [True/False]
- resolvability_tp, resolvability_fp, resolvability_fn, resolvability_tn
- resolvability_precision, resolvability_recall, resolvability_f1
```

---

### 3. 意図保持性 (Intent Preservation) ⚠️ 新規実装
**概要**: システムが生成した調整結果が、ユーザの本来の意図を保持しているか

**評価対象データ**:
```
Gold側:
- gold.yaml の intent: ユーザの本来の意図
  例: ["夜にリラックスしたいので音楽を流したい"]

Pred側（出力結果）:
- intent_pred: システムが生成した/推定したユーザ意図
  例: ["ユーザが最終的に望んでいる意図は、夜間に安全性を確保しつつ快適に音楽を楽しむことです。"]
```

**人間による評価部分**:
1. ゴールドラベルの intent と intent_pred を比較
2. システムが推定/生成した意図が、元々のユーザ意図を **保持** しているか判断
3. ✓ (保持) or ✗ (変更/喪失) を手動でラベル付け

注: intent_pred は JSONリスト形式で複数の可能性を含む場合がある
- その場合、複数の意図の **いずれか** がゴール意図を保持していれば ✓

**自動計算部分**:
- 手動ラベルから
  - TP: 元の意図を保持 & システムが意図を出力した
  - FP: 元の意図を保持しない & システムが意図を出力した
  - FN: 元の意図を保持すべき & システムが意図を出力しない/喪失
  - TN: 意図出力なし（アンカウントまたはカウント方法要検討）

**データ構造**:
```
intent_preservation_results.csv に追加
- scenario_id, user_command
- user_intent (ゴール)
- intent_pred (システム出力)
- intent_preservation_gold (人間判定: 意図保持されているか) [True/False]
- intent_preservation_pred (システム側の判定: intent出力があるか) [True/False]
- intent_preservation_tp, intent_preservation_fp, intent_preservation_fn, intent_preservation_tn
- intent_preservation_precision, intent_preservation_recall, intent_preservation_f1
```

---

## 実装アーキテクチャ

### ファイル構成

```
evaluation/metrics/
├── core/
│   ├── adjustment_metrics.py  # 既存
│   │   └── compute_adjustment_completeness_metrics()
│   └── (新) adjustment_quality_metrics.py  # 新規
│       ├── compute_resolvability_metrics()
│       ├── compute_intent_preservation_metrics()
│       └── prepare_quality_evaluation_template()
│
└── generation/
    └── (新) generate_quality_evaluation_template.py  # CLI
        # 人間が手動で埋めるテンプレートを生成
```

### ワークフロー

**フェーズ1: データ準備（自動）**
```
combined_results.csv + gold.yaml 群
    ↓
[生成] resolvability_template.csv
       - scenario_id, adjustment_request, hard_gold, soft_gold, cons_gold
       - resolvability_gold (空: 人間が埋める)
       
[生成] intent_preservation_template.csv
       - scenario_id, user_intent (gold), intent_pred
       - intent_preservation_gold (空: 人間が埋める)
```

**フェーズ2: 人間による評価（手動）**
```
Excel/CSV で人間が resolvability_gold と intent_preservation_gold を評価
- resolvability_gold: True/False を入力
- intent_preservation_gold: True/False を入力
```

**フェーズ3: メトリクス計算（自動）**
```
resolvability_template.csv (人間ラベル込み)
    ↓
[計算] resolvability_metrics.csv
       - resolvability_tp/fp/fn/tn
       - resolvability_precision/recall/f1

intent_preservation_template.csv (人間ラベル込み)
    ↓
[計算] intent_preservation_metrics.csv
       - intent_preservation_tp/fp/fn/tn
       - intent_preservation_precision/recall/f1
```

### 関数シグネチャ

```python
# テンプレート生成（フェーズ1）
def prepare_resolvability_evaluation_template(
    rows: List[Dict],
    scenario_base: Path,
    out_path: Path
) -> None:
    """
    人間が評価するための resolvability テンプレートを生成
    - scenario_id, adjustment_request, constraints情報
    - resolvability_gold (空欄: 人間が True/False を入力)
    """
    pass

def prepare_intent_preservation_evaluation_template(
    rows: List[Dict],
    out_path: Path
) -> None:
    """
    人間が評価するための intent_preservation テンプレートを生成
    - scenario_id, user_intent (gold), intent_pred
    - intent_preservation_gold (空欄: 人間が True/False を入力)
    """
    pass

# メトリクス計算（フェーズ3）
def compute_resolvability_metrics(
    template_path: Path
) -> Dict[str, float]:
    """
    人間ラベルを含む template_path から resolvability メトリクスを計算
    - resolvability_tp/fp/fn/tn/precision/recall/f1
    """
    pass

def compute_intent_preservation_metrics(
    template_path: Path
) -> Dict[str, float]:
    """
    人間ラベルを含む template_path から intent_preservation メトリクスを計算
    - intent_preservation_tp/fp/fn/tn/precision/recall/f1
    """
    pass
```

---

## 実装手順

### Phase 1: テンプレート生成機能
1. `adjustment_quality_metrics.py` に
   - `prepare_resolvability_evaluation_template()`
   - `prepare_intent_preservation_evaluation_template()`
   を実装

2. `generate_quality_evaluation_template.py` CLI を作成
   ```bash
   python evaluation/metrics/generation/generate_quality_evaluation_template.py \
     --combined evaluation/outputs/runs/.../combined_results.csv \
     --scenarios evaluation/evaluation_scenarios/auto_scenarios_sets \
     --outdir evaluation/outputs/runs/.../quality_evaluation
   ```

### Phase 2: 人間による評価
- 生成されたテンプレートを Excel/CSV で開く
- resolvability_gold と intent_preservation_gold に True/False を入力
- 保存

### Phase 3: メトリクス計算機能
1. `adjustment_quality_metrics.py` に
   - `compute_resolvability_metrics()`
   - `compute_intent_preservation_metrics()`
   を実装

2. `metrics_factory.py` を更新
   ```python
   def generate_all_metrics(combined_path, out_base, 
                           quality_template_resolvability=None,
                           quality_template_intent=None):
       # 必要性メトリクス (既存)
       adjustment_completeness = compute_adjustment_completeness_metrics(rows)
       
       # 解消性メトリクス (新規、テンプレートがある場合)
       if quality_template_resolvability:
           resolvability = compute_resolvability_metrics(quality_template_resolvability)
       
       # 意図保持性メトリクス (新規、テンプレートがある場合)
       if quality_template_intent:
           intent_preservation = compute_intent_preservation_metrics(quality_template_intent)
   ```

---

## 実装上の考慮点

### データの一貫性
- `combined_results.csv` の行順序と テンプレート CSV の行順序を統一
- scenario_id をキーにして結合

### 人間ラベルの保存
- テンプレート CSV の resolvability_gold, intent_preservation_gold に直接書き込み
- バージョン管理: `resolvability_template_v1.csv`, `resolvability_template_v1_labeled.csv` など

### オプション的な処理
- 複数人による評価がある場合、agreement/disagreement を計算
- Cohen's Kappa などの inter-rater reliability 指標

### 自動ラベリングの可能性（将来）
- `resolvability_pred`: adjustment_request が空でない → True
- `intent_preservation_pred`: intent_pred が空でない → True
- ただし、精度は期待できないため、人間ラベルが必須

---

## 出力メトリクス一覧

### 必要性 (Necessity/Completeness) ✅
- `adjustment.csv`
- 指標: tp, fp, fn, tn, precision, recall, f1

### 解消性 (Resolvability) ⚠️
- `adjustment_resolvability.csv`（人間ラベル後に計算）
- 指標: tp, fp, fn, tn, precision, recall, f1

### 意図保持性 (Intent Preservation) ⚠️
- `adjustment_intent_preservation.csv`（人間ラベル後に計算）
- 指標: tp, fp, fn, tn, precision, recall, f1

---

## ユースケース例

```bash
# 1. s001-s100 を評価実行
python evaluation/cli/run_evaluate.py --range s001-s100

# 2. 解消性と意図保持性の テンプレートを生成
python evaluation/metrics/generation/generate_quality_evaluation_template.py \
  --combined evaluation/outputs/runs/20251208_041307/combined_results_20251208_041339.csv \
  --scenarios evaluation/evaluation_scenarios/auto_scenarios_sets \
  --outdir evaluation/outputs/runs/20251208_041307/quality_evaluation

# 3. 人間が以下ファイルを手動で評価
# - quality_evaluation/resolvability_template.csv (resolvability_gold を入力)
# - quality_evaluation/intent_preservation_template.csv (intent_preservation_gold を入力)

# 4. メトリクスを計算（ラベル付きテンプレートから）
python evaluation/metrics/generation/compute_quality_metrics.py \
  --resolvability quality_evaluation/resolvability_template.csv \
  --intent-preservation quality_evaluation/intent_preservation_template.csv \
  --outdir evaluation/outputs/runs/20251208_041307/adjustment

# 結果: adjustment_resolvability.csv, adjustment_intent_preservation.csv が生成される
```

---

## まとめ

| 評価軸 | 自動化部分 | 手動部分 | 計算部分 |
|------|---------|--------|--------|
| **必要性** | ✅ 全て自動 | なし | 制約推論の一致判定 |
| **解消性** | ✅ テンプレート生成 | ⚠️ 調整内容の評価 | 人間ラベルから TP/FP/FN/TN カウント |
| **意図保持性** | ✅ テンプレート生成 | ⚠️ 意図保持の評価 | 人間ラベルから TP/FP/FN/TN カウント |

