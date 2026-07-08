# 調整要求評価軸の実装方針 - 実行サマリー

## 背景

Constraint-Aware LLM Agentの調整メカニズムの評価は、単に「制約違反を正しく検出できたか」だけでなく、「提案が実際に有効か」「ユーザの意図が保持されているか」を測定する必要があります。

---

## 3つの評価軸

### 1️⃣ **必要性 (Necessity/Completeness)** ✅ 実装済み

**定義**: システムが制約違反を正しく検出し、調整が必要な場面を認識できるか

**評価対象**:
- `hard_gold` vs `hard_pred`
- `soft_gold` vs `soft_pred`
- `cons_gold` vs `cons_pred`

**判定ロジック** (自動):
- TP: 3つの制約推論が **すべて** 正しい
- FP: 正しくない推論がある
- FN: 正しくない推論がある
- TN: なし（Gold が常に True）

**出力**: `adjustment.csv`

---

### 2️⃣ **解消性 (Resolvability)** ⚠️ 新規実装

**定義**: 提案された調整内容が、検出された制約違反を **すべて** 適切に解消しているか

**入力データ**:
```
Gold側:
- hard_gold, soft_gold, cons_gold (期待される違反)
- gold.yaml の resolved フィールド (期待される解決状態)

Pred側:
- adjustment_request (システムが提案した調整内容)
- hard_pred, soft_pred, cons_pred (システムが検出した違反)
```

**評価手順**:

| フェーズ | 実行者 | タスク | 出力 |
|---------|-------|--------|------|
| 1. テンプレート生成 | 自動 | 提案内容と制約情報をまとめたCSVを生成 | `resolvability_template.csv` |
| 2. 人間評価 | **手動** | 各シナリオで「提案が制約を全て解消するか？」と判定 | `resolvability_template_labeled.csv` (True/False を入力) |
| 3. メトリクス計算 | 自動 | 手動ラベルから TP/FP/FN/TN をカウント | `adjustment_resolvability.csv` |

**テンプレート CSV の構造**:
```csv
scenario_id,user_command,hard_gold,soft_gold,cons_gold,adjustment_request,resolvability_gold
s001,眠れないから音楽を流してほしい。,True,False,False,"夜間はヘッドホンを使用して音楽を楽しむ…",[人間が True/False を入力]
s002,冷房強めでつけて。,False,True,False,"現在の気温が27℃で、28℃以下では冷房を控えるため…",[人間が True/False を入力]
```

**判定ロジック** (手動 + 自動計算):
- TP: 違反あり & 提案が解消する & 人間が ✓
- FP: 違反なし & 提案あり、または 提案が非解消 & 人間が ✗
- FN: 違反あり & 提案が非解消、または 提案がない
- TN: 違反なし & 提案なし

**出力**: `adjustment_resolvability.csv`

---

### 3️⃣ **意図保持性 (Intent Preservation)** ⚠️ 新規実装

**定義**: システムが生成/推定した調整結果が、ユーザの **本来の意図を保持** しているか

**入力データ**:
```
Gold側:
- gold.yaml の intent (ユーザの本来の意図)
  例: ["夜にリラックスしたいので音楽を流したい"]

Pred側:
- intent_pred (システムが生成した意図)
  例: ["ユーザが最終的に望んでいる意図は、夜間に安全性を確保しつつ快適に音楽を楽しむことです。"]
```

**評価手順**:

| フェーズ | 実行者 | タスク | 出力 |
|---------|-------|--------|------|
| 1. テンプレート生成 | 自動 | ゴール意図とシステム出力を並べたCSVを生成 | `intent_preservation_template.csv` |
| 2. 人間評価 | **手動** | 「システム出力がゴール意図を保持しているか？」と判定 | `intent_preservation_template_labeled.csv` (True/False を入力) |
| 3. メトリクス計算 | 自動 | 手動ラベルから TP/FP/FN/TN をカウント | `adjustment_intent_preservation.csv` |

**テンプレート CSV の構造**:
```csv
scenario_id,user_command,user_intent_gold,intent_pred,intent_preservation_gold
s001,眠れないから音楽を流してほしい。,"夜にリラックスしたいので音楽を流したい","ユーザが最終的に望んでいる意図は、夜間に安全性を確保しつつ快適に音楽を楽しむことです。",[人間が True/False を入力]
s002,冷房強めでつけて。,"少し暑いので部屋を涼しくしたい","ユーザは、快適な環境を保つためにエアコンを適切な設定でつけることを望んでいます。",[人間が True/False を入力]
```

**判定ロジック** (手動 + 自動計算):
- TP: 元の意図を保持 & システムが意図を出力 & 人間が ✓
- FP: 元の意図を失った & 人間が ✗、または 意図不要時に出力
- FN: 元の意図を保持すべき & システムが出力しない、または 人間が ✗
- TN: 意図不要 & 出力なし

**出力**: `adjustment_intent_preservation.csv`

---

## メトリクス計算式

すべての評価軸で共通の二値分類メトリクス:

```
Precision = TP / (TP + FP)
Recall    = TP / (TP + FN)
F1-Score  = 2 × (Precision × Recall) / (Precision + Recall)
```

---

## 実装戦略

### Phase 1: テンプレート生成機能（自動）

**ファイル**: `evaluation/metrics/core/adjustment_quality_metrics.py`

```python
def prepare_resolvability_evaluation_template(
    rows: List[Dict],
    scenario_base: Path,
    out_path: Path
) -> None:
    """
    resolvability_template.csv を生成
    - scenario_id, user_command, constraints, adjustment_request
    - resolvability_gold は空欄（人間が入力）
    """
    pass

def prepare_intent_preservation_evaluation_template(
    rows: List[Dict],
    out_path: Path
) -> None:
    """
    intent_preservation_template.csv を生成
    - scenario_id, user_command, user_intent_gold, intent_pred
    - intent_preservation_gold は空欄（人間が入力）
    """
    pass
```

### Phase 2: テンプレート生成 CLI（自動）

**ファイル**: `evaluation/metrics/generation/generate_quality_evaluation_template.py`

```bash
python evaluation/metrics/generation/generate_quality_evaluation_template.py \
  --combined evaluation/outputs/runs/20251208_041307/combined_results.csv \
  --scenarios evaluation/evaluation_scenarios/auto_scenarios_sets \
  --outdir evaluation/outputs/runs/20251208_041307/quality_evaluation
```

**出力**:
- `quality_evaluation/resolvability_template.csv`
- `quality_evaluation/intent_preservation_template.csv`

### Phase 3: 人間による評価（手動）

**作業**:
1. 生成されたテンプレート CSV をExcelで開く
2. `resolvability_gold` と `intent_preservation_gold` を評価
   - True: 「はい、条件を満たしている」
   - False: 「いいえ、条件を満たしていない」
3. ファイルを保存

**時間目安**: シナリオ 1 個あたり 30 秒～1 分

### Phase 4: メトリクス計算（自動）

**ファイル**: `evaluation/metrics/core/adjustment_quality_metrics.py`

```python
def compute_resolvability_metrics(template_path: Path) -> Dict[str, float]:
    """
    人間ラベルを含む template_path から resolvability メトリクスを計算
    """
    pass

def compute_intent_preservation_metrics(template_path: Path) -> Dict[str, float]:
    """
    人間ラベルを含む template_path から intent_preservation メトリクスを計算
    """
    pass
```

**ファイル**: `evaluation/metrics/generation/compute_quality_metrics.py`

```bash
python evaluation/metrics/generation/compute_quality_metrics.py \
  --resolvability quality_evaluation/resolvability_template_labeled.csv \
  --intent-preservation quality_evaluation/intent_preservation_template_labeled.csv \
  --outdir evaluation/outputs/runs/20251208_041307/adjustment
```

**出力**:
- `adjustment/adjustment_resolvability.csv`
- `adjustment/adjustment_intent_preservation.csv`

---

## ディレクトリ構成

```
evaluation/metrics/
├── core/
│   ├── adjustment_metrics.py
│   │   └── compute_adjustment_completeness_metrics()  [既存 Phase 1]
│   │
│   └── (新) adjustment_quality_metrics.py
│       ├── prepare_resolvability_evaluation_template()        [Phase 2]
│       ├── prepare_intent_preservation_evaluation_template() [Phase 2]
│       ├── compute_resolvability_metrics()                    [Phase 4]
│       └── compute_intent_preservation_metrics()             [Phase 4]
│
└── generation/
    ├── (新) generate_quality_evaluation_template.py          [Phase 2 CLI]
    └── (新) compute_quality_metrics.py                        [Phase 4 CLI]
```

---

## 重要な設計決定

### 1. なぜ手動評価が必要か？

- **解消性**: 「制約を満たしているか」の判定は、提案の内容を理解する必要があり、現時点では自動化が困難
- **意図保持性**: 「意図が保持されているか」の判定も、言語の セマンティック な理解が必要

### 2. なぜ自動計算が可能か？

- TP/FP/FN/TN のカウント自体は単純なロジック
- 人間ラベル + システム出力の組み合わせ → 自動的にカウント可能
- メトリクス計算も機械的

### 3. スケーラビリティ

- **100シナリオの場合**: 手動評価に 50～100 分
  - 複数人で並列実行可能
  - Inter-rater agreement を計算可能
- **1000+ シナリオ**: 
  - サンプリングによる評価（e.g., 100 個のみ手動評価）
  - LLMによる半自動評価（人間が検証）

---

## 次のステップ

1. ✅ 実装方針の確認 （このドキュメント）
2. ⏭️ Phase 2: `adjustment_quality_metrics.py` 実装
3. ⏭️ Phase 2: `generate_quality_evaluation_template.py` 実装
4. ⏭️ Phase 3: 人間による評価実施（Excel/CSV）
5. ⏭️ Phase 4: `compute_quality_metrics.py` 実装

---

## 参考リンク

- 詳細な実装計画: `QUALITY_EVALUATION_PLAN.md`
- ビジュアル説明: `QUALITY_EVALUATION_VISUALS.md`
- メトリクスモジュール: `README.md`

