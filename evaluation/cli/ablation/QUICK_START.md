# Ablation Evaluation Quick Start Guide

## 概要

v7.2 のアブレーション評価では、制約推論モジュールのバックエンドを切り替えて効果を比較します。

## 比較する4条件

| 条件 | ハード制約推論 | ソフト・整合性制約推論 | フォルダ名 |
|-----|-------------|---------------------|----------|
| A | LLMダイレクト | LLMダイレクト | `hard_llm__softcons_llm` |
| B | src推論 | LLMダイレクト | `hard_src__softcons_llm` |
| C | LLMダイレクト | src推論 | `hard_llm__softcons_src` |
| D | src推論 | src推論 (ベースライン) | `hard_src__softcons_src` |

## 使い方

**デフォルトでは全4条件を一度の実行で評価し、同一タイムスタンプ配下に出力します。**

```bash
# v7.2 ルートから実行
cd .

# 全4条件でs001-s003を評価（デフォルト動作）
python3 evaluation/experiments/ablation_evaluation/run.py --range s001-s003

# 全4条件で単一シナリオを評価
python3 evaluation/experiments/ablation_evaluation/run.py --scenario s001

# 特定条件のみ実行したい場合（例: 条件A,D）
python3 evaluation/experiments/ablation_evaluation/run.py --range s001-s003 --conditions A,D
```

## 出力構造

```
evaluation/results/ablation_evaluation/{YYYYMMDD}/{HHMMSS}/
├── hard_llm__softcons_llm/
│   ├── combined_results_*.csv
│   ├── detection/
│   │   ├── hard.csv      # ハード制約検出メトリクス
│   │   ├── soft.csv      # ソフト制約検出メトリクス
│   │   └── cons.csv      # 整合性制約検出メトリクス
│   ├── constraint_accuracy/
│   │   └── constraint_accuracy.csv
│   ├── adjustment/
│   │   ├── resolution/evaluation/adjustment_resolution_evaluation.csv
│   │   └── intent_preservation/adjustment_intent_preservation_evaluation.csv
│   └── scenarios/
│       ├── s001/results.csv
│       ├── s002/results.csv
│       └── ...
├── hard_llm__softcons_src/
│   └── (同様の構造)
├── hard_src__softcons_llm/
│   └── (同様の構造)
└── hard_src__softcons_src/
    └── (同様の構造)
```

## 技術詳細

### ハード制約のバックエンド切替

- **環境変数**: `CILA_HARD_BACKEND`
  - `LLM`: LLMダイレクト判定（`evaluation/prompts/hard/prompt_direct.py`）
  - `SRC`: 既存のsrc推論（`src/cila/constraints/hard/detector.py`）
- **切替箇所**: `src/cila/constraints/hard/detector.py::detect_critical_conflict()`

### ソフト・整合性制約のバックエンド切替

- **プロンプトモジュール指定**:
  - LLM: `evaluation.prompts.soft.prompt_cot`, `evaluation.prompts.consistency.prompt_cot`
  - SRC: `src.cila.constraints.soft.prompt`, `src.cila.constraints.consistency.prompt`
- **切替箇所**: `evaluation/experiments/ablation_evaluation/backends.py::resolve_prompts()`

## 実装ファイル

- `evaluation/experiments/ablation_evaluation/run.py`: メインCLI
- `evaluation/experiments/ablation_evaluation/backends.py`: 条件解決・バックエンド設定
- `evaluation/experiments/ablation_evaluation/hard_llm_client.py`: ハードLLMダイレクト実行
- `evaluation/prompts/hard/prompt_direct.py`: ハード制約LLMプロンプト
- `src/cila/constraints/hard/detector.py`: バックエンド切替スイッチ（修正済み）

## 評価メトリクス

各条件の実行後、以下が自動生成されます：

### 1. 制約違反検出メトリクス (`detection/`)
- `hard.csv`: ハード制約検出の精度（TP, FP, FN, TN, Precision, Recall, F1）
- `soft.csv`: ソフト制約検出の精度
- `cons.csv`: 整合性制約検出の精度

### 2. 制約精度 (`constraint_accuracy/`)
- `constraint_accuracy.csv`: 制約タイプごとの検出精度

### 3. 調整要求評価テンプレート (`adjustment/`)
- `resolution/evaluation/adjustment_resolution_evaluation.csv`: 調整要求の解消性評価用
- `intent_preservation/adjustment_intent_preservation_evaluation.csv`: 意図保持性評価用

**手動評価の手順:**
1. 評価CSVを開き、`resolved`列や`preserved`列にTrue/Falseを入力
2. メトリクス計算ツールで指標を算出:
```bash
python3 evaluation/tools/metrics/resolution.py --eval-file <path_to_evaluation.csv>
python3 evaluation/tools/metrics/intent.py --eval-file <path_to_evaluation.csv>
```

## 注意事項

- ソフト・整合性のLLMダイレクトは既存の `evaluation/prompts/{soft,consistency}/prompt_cot.py` を使用
- 全条件で同一シナリオを実行するため、結果の公平な比較が可能
- src実行やtests実行には影響なし（`CILA_HARD_BACKEND`未設定時はsrc推論）
- 各条件で検出メトリクスが自動生成され、条件間の違いを定量的に比較可能
