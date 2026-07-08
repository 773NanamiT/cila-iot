# Ablation Evaluation Implementation Summary

実装日: 2025年12月14日
バージョン: constraint-aware-iot-control

## 実装内容

v7.2 に制約推論のアブレーション評価機能を追加しました。ハード制約とソフト・整合性制約の推論バックエンドを切り替え、4条件での比較評価が可能です。

## 追加ファイル

### 評価実験フォルダ
- `evaluation/experiments/ablation_evaluation/run.py`: メインCLI実行スクリプト
- `evaluation/experiments/ablation_evaluation/backends.py`: バックエンド条件管理
- `evaluation/experiments/ablation_evaluation/hard_llm_client.py`: ハード制約LLMダイレクト実行
- `evaluation/experiments/ablation_evaluation/README.md`: 実験概要
- `evaluation/experiments/ablation_evaluation/QUICK_START.md`: 使い方ガイド

### プロンプトテンプレート
- `evaluation/prompts/hard/prompt_direct.py`: ハード制約LLMダイレクト用プロンプト

### 修正ファイル
- `src/cila/constraints/hard/detector.py`: `CILA_HARD_BACKEND` 環境変数によるバックエンド切替実装

## 比較する4条件

| 条件 | ハード制約 | ソフト・整合性 | ラベル |
|-----|----------|-------------|--------|
| A | LLM | LLM | `hard_llm__softcons_llm` |
| B | SRC | LLM | `hard_src__softcons_llm` |
| C | LLM | SRC | `hard_llm__softcons_src` |
| D | SRC | SRC | `hard_src__softcons_src` (ベースライン) |

## 使用例

**一度の実行で全4条件を評価し、同一タイムスタンプ配下に出力:**

```bash
# 全4条件で評価（デフォルト動作）
python3 evaluation/experiments/ablation_evaluation/run.py --range s001-s003

# 全4条件で単一シナリオ
python3 evaluation/experiments/ablation_evaluation/run.py --scenario s001

# 特定条件のみ実行
python3 evaluation/experiments/ablation_evaluation/run.py --range s001-s003 --conditions A,D
```

## 出力先

```
evaluation/results/ablation_evaluation/{YYYYMMDD}/{HHMMSS}/{condition_label}/
├── combined_results_*.csv
├── detection/
│   ├── hard.csv    # ハード制約検出メトリクス
│   ├── soft.csv    # ソフト制約検出メトリクス
│   └── cons.csv    # 整合性制約検出メトリクス
├── constraint_accuracy/
│   └── constraint_accuracy.csv
├── adjustment/
│   ├── resolution/evaluation/adjustment_resolution_evaluation.csv
│   └── intent_preservation/adjustment_intent_preservation_evaluation.csv
└── scenarios/
    ├── {scenario_id}/results.csv
    └── ...
```

## 技術実装

### ハード制約バックエンド切替
- 環境変数 `CILA_HARD_BACKEND` で制御
- `detector.py` がLLM/SRCを判定し、適切な関数を呼び出し
- LLM時は `hard_llm_client.py` の `detect_hard_via_llm()` を使用

### ソフト・整合性バックエンド切替
- プロンプトモジュール指定で制御
- LLM: `evaluation.prompts.{soft,consistency}.prompt_cot`
- SRC: `src.cila.constraints.{soft,consistency}.prompt`

## テスト結果

- s001 で全4条件が正常実行を確認
- 条件A（LLM+LLM）ではハード制約判定が異なる結果を生成（期待通り）
- 出力構造は統一フォーマットに準拠

## 影響範囲

- **評価実験のみ**: src実行、tests実行には影響なし
- **後方互換性**: 既存の評価実験（comparative, prompt_methods等）は変更なし
- **拡張性**: 新たなバックエンド追加が容易

## 今後の拡張可能性

1. 検出メトリクス（detection/）の自動生成
2. 条件間の結果比較CSV自動生成
3. 他のLLMプロンプト手法（fewshot, cot_sr等）への対応
4. 実行時間・コスト計測の追加
