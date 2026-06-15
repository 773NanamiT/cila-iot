# LLM Judge (Configurable)

`eval/logs/run_*/` の結果に対して、rubric採点をLLMで後付け実行する仕組みです。

## 1. 目的

- 人手でしか埋めにくい rubric 項目を LLM で一次採点
- 採点項目・出力キーを `judge_config.yaml` で自由に編集
- 最終的に人手で上書き・修正可能

## 2. ファイル

- `judge_config.yaml`: 評価タスク定義（rubric/出力列/モデル設定）
- `run_llm_judge.py`: 実行スクリプト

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
