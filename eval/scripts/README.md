# eval/scripts

全体の実行手順は `../README.md` を参照してください。

- aggregate_error_analysis.py: 誤り分析CSVから主要指標を集計・出力
- run_and_compare_scenarios.py: 指定シナリオを実行して gold/pred 比較CSVを出力
- run_eval_with_detailed_logs.py: eval/logs にフェーズ別JSON・標準出力ログ・集計CSVを保存
- run_abcd_comparative.py: A/B/C/D の backend プロファイルを順番に実行して比較CSVを生成
- build_run_report.py: eval/logs から eval/reports/run_* の Markdown/JSON/HTML を生成
- build_scenario_scoreboard.py: run結果からシナリオ別スコア一覧CSVを生成

## 使い方

1. `../error_analysis/` の各CSVを記入
2. `python aggregate_error_analysis.py` を実行
3. Consistency FP breakdown, Understanding-linked FN rate, Multi-constraint partial detection rate を出力

Jupyter からも `!python ../scripts/aggregate_error_analysis.py` で呼び出せます。

## シナリオ比較の実行

```bash
python run_and_compare_scenarios.py --scenarios s061 s062 s063 s064 s065
```

実行後、`../error_analysis/pilot_run_comparison.csv` に以下が出力されます。

- gold_hard/soft/cons と pred_hard/soft/cons
- hard_fp/fn, soft_fp/fn, cons_fp/fn

## 詳細ログ付き評価実行（eval内で完結）

```bash
python run_eval_with_detailed_logs.py --range s061-s065
```

または:

```bash
python run_eval_with_detailed_logs.py --scenarios s061 s062 s063
python run_eval_with_detailed_logs.py --all-auto
```

進行状況を実行中に表示できます。

```bash
python run_eval_with_detailed_logs.py --range s061-s065 --progress-style spinner
python run_eval_with_detailed_logs.py --range s061-s065 --progress-style dots
python run_eval_with_detailed_logs.py --range s061-s065 --progress-style minimal
```

進捗表示を無効化する場合:

```bash
python run_eval_with_detailed_logs.py --range s061-s065 --no-live-progress
```

## LLM Judge 自動実行

`OPENAI_API_KEY` が設定されている場合、`run_eval_with_detailed_logs.py` 実行後に
`eval/llm_judge/run_llm_judge.py` が自動実行されます（既定で `--task all`）。

無効化する場合:

```bash
python run_eval_with_detailed_logs.py --range s061-s065 --no-llm-judge
```

タスクや設定を指定する場合:

```bash
python run_eval_with_detailed_logs.py --range s061-s065 --llm-judge-task consistency_review
python run_eval_with_detailed_logs.py --range s061-s065 --llm-judge-config ../llm_judge/judge_config.yaml
python run_eval_with_detailed_logs.py --range s061-s065 --llm-judge-max-cases 5
```

## シナリオ別スコア一覧の生成

```bash
python build_scenario_scoreboard.py --run-dir ../logs/run_20260413_124903
```

`run_eval_with_detailed_logs.py` 実行後には、同じ run ディレクトリに
scoreboard も自動生成されます（既定動作）。

自動生成を無効化する場合:

```bash
python run_eval_with_detailed_logs.py --range s061-s065 --no-scoreboard
```

出力:

- `../logs/<run>/scenario_scoreboard.csv`
- `../logs/<run>/scenario_scoreboard_sorted_by_score_desc.csv`
- `../logs/<run>/scenario_scoreboard_sorted_by_score_asc.csv`
- `../logs/<run>/scenario_scoreboard_failures.csv`

列定義とスコアの意味:

- `../SCOREBOARD_COLUMN_GUIDE.md`

## グラフ化・可視化レポートの生成

```bash
python build_visualizations.py --run-dir ../logs/run_20260413_145955
```

出力:

- `scenario_scores_distribution.png`: base_score_3 の度数分布
- `constraint_match_rates.png`: Hard/Soft/Consistency 一致率の棒グラフ
- `llm_scores_distribution.png`: LLM 評価スコアのヒストグラム
- `error_buckets_breakdown.png`: エラーバケット分布のパイチャート
- `scenario_report.html`: 上記をまとめた HTML レポート（ブラウザで開く）

matplotlib が必要です：

```bash
pip install matplotlib seaborn
```

出力先は `../logs/run_YYYYMMDD_HHMMSS/` です。

- run_summary.csv: 実行結果と FP/FN/TP/TN、実行時間
- metrics.json: Hard/Soft/Consistency の混同行列と P/R/F1
- scenarios/*.json: フェーズ別中間結果、trace、最終結果の詳細
- stdout/*.log: パイプラインの生ログ
- manual_labeling/error_analysis_consistency_review_prefill.csv: Consistency 用の手動記入シート（自動候補付き）
- manual_labeling/error_analysis_hard_soft_review_prefill.csv: Hard/Soft 用の手動記入シート（自動候補付き）
- manual_labeling/multi_constraint_review_prefill.csv: Multi-constraint 用の手動記入シート（自動候補付き）

同じ run に対応するレポート bundle は `../reports/run_YYYYMMDD_HHMMSS/` に生成され、
`README.md` / `RESULTS_AND_CONSIDERATIONS.md` / `CRITERIA_RESULT_MAPPING.md` / `summary.json` / `scenario_report.html` を含みます。

`run_abcd_comparative.py` から呼ばれた run では、
`../reports/comparison_YYYYMMDD_HHMMSS/A` のように comparison タイムスタンプ配下に保存されます。

手動付与ルールは `../error_analysis/MANUAL_LABELING_GUIDE.md` を参照してください。

## A/B/C/D 比較実行

```bash
python run_abcd_comparative.py --range s061-s065
```

各 variant ごとに `run_eval_with_detailed_logs.py` が実行され、
`../logs/comparative/comparison_YYYYMMDD_HHMMSS/` 以下に比較結果が出力されます。
