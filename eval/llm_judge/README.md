# LLM Judge (Configurable)

`eval/logs/run_*/` の結果に対して、rubric採点をLLMで後付け実行する仕組みです。

## 1. 目的

- 人手でしか埋めにくい rubric 項目を LLM で一次採点
- 採点項目・出力キーを `judge_config.yaml` で自由に編集
- 最終的に人手で上書き・修正可能

## 2. ファイル

- `judge_config.yaml`: 評価タスク定義（rubric/出力列/モデル設定）
- `run_llm_judge.py`: 実行スクリプト
- `adjustment_program_eval.py`: 調整要求の hard/soft を外部ツールで決定的に再評価するモジュール

## 2.1 調整要求の品質保証（adjustment_request_review・ハイブリッド）

調整要求が「制約を解消し / 新たな違反を出さず / 意図を保持」しているかを次の3軸で採点します。

- `axis_violations_resolved` (0/1): violations_to_resolve の全違反を解消したか
- `axis_no_new_violations` (0/1): 新たな違反を生んでいないか
- `axis_intent_preserved` (0/2): ユーザの主目的を保持しているか

判定はハイブリッドです。

- **hard / soft**: `adjustment_program_eval` が「調整後操作」を本体と同じ外部ツール
  (`evaluate_hard_constraints` / `evaluate_soft_rule`) で**決定的に再評価**し、executable な
  操作で違反が再発/新規発生する場合は LLM スコアを**厳しい方向にのみ上書き**します
  (`program_overrides` 列に記録)。
- **soft の許容判断・整合性・意図**: プログラム判定不可のため LLM が採点
  (`llm_soft_acceptable` 等)。
- 機器操作に正規化できない自然文のみの提案は `prog_normalization_failures` に記録し、
  `sub_error=I2`（実行不能）として厳しめに採点します。

context / rules は本体と同じ `evaluation/evaluation_scenarios/auto_scenarios_sets/<case_id>`
から読み込みます（log にある調整後操作 + scenario set のルール、の組み合わせ）。
パイプライン本体・比較実験・他タスクには影響しません。

## 3. 実行例

```bash
cd ./eval/llm_judge
python run_llm_judge.py --run-dir ../logs/run_20260413_124903 --task all
```

個別タスクのみ:

```bash
python run_llm_judge.py --run-dir ../logs/run_20260413_124903 --task consistency_review
```

テスト実行（LLM未呼び出し）:

```bash
python run_llm_judge.py --run-dir ../logs/run_20260413_124903 --task all --dry-run --max-cases 3
```

## 4. 出力

各タスク定義の `output_csv` に以下が追記されたCSVを生成します。

- `llm_<rubric key>`
- `llm_<extra_output_keys>`
- `llm_total`
- `llm_confidence`
- `llm_judge_comment`
- `llm_error`

例:

- `manual_labeling/error_analysis_consistency_review_llm.csv`
- `manual_labeling/error_analysis_hard_soft_review_llm.csv`
- `manual_labeling/multi_constraint_review_llm.csv`

## 5. カスタマイズ

`judge_config.yaml` の編集ポイント:

- `llm.model`, `temperature`, `max_tokens`
- `tasks.<task>.rubric`: 評価項目の追加/削除
- `tasks.<task>.extra_output_keys`: 補助出力キー
- `tasks.<task>.input_csv`, `output_csv`

rubricの key 名は、そのまま `llm_<key>` 列になります。
