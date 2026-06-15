# Eval Usage Guide

このディレクトリでの評価実行手順を、最短で使える形にまとめています。

## 1) 最短実行

`eval/scripts` で以下を実行します。

```bash
python run_eval_with_detailed_logs.py --range s001-s030
```

この1コマンドで以下が実行されます。

- シナリオ評価実行
- `run_summary.csv` / `metrics.json` / フェーズ別JSON出力
- 手動レビュー用 prefill CSV 生成
- シナリオ別 scoreboards 自動生成
- `eval/reports/run_YYYYMMDD_HHMMSS/` のレポート bundle 自動生成
- `OPENAI_API_KEY` があれば LLM judge 自動実行

グラフも同時に生成したい場合：

```bash
python run_eval_with_detailed_logs.py --range s001-s030 --visualize
```

その場合、さらに以下が生成されます。

- `scenario_scores_distribution.png`: base_score_3 の度数分布
- `constraint_match_rates.png`: Hard/Soft/Consistency 一致率
- `llm_scores_distribution.png`: LLM 評価スコアのヒストグラム
- `error_buckets_breakdown.png`: エラーバケット分布
- `scenario_report.html`: 上記をまとめた HTML レポート（ブラウザで開く）

### A/B/C/D を比較実行する場合

`A/B/C/D` の backend プロファイルをまとめて回して比較したい場合は、
`run_abcd_comparative.py` を使います。

```bash
python run_abcd_comparative.py --range s001-s030
```

この実行では各 variant ごとに通常の `run_eval_with_detailed_logs.py` が呼ばれるため、
出力内容は既存の eval ログ形式と同じです。

比較用の出力も追加されます。

- `comparison_summary.csv`: variant ごとの long-format 一覧
- `comparison_matrix.csv`: scenario ごとの横持ち比較
- `comparison_metrics.json`: variant 別の集計メトリクス
- `comparison_manifest.json`: 実行した variant と run_dir の対応表

## 2) 出力先

出力先は `eval/logs/run_YYYYMMDD_HHMMSS/` です。

主要ファイル:

- `run_summary.csv`
- `metrics.json`
- `scenarios/*.json`
- `stdout/*.log`
- `stderr/*.log`
- `manual_labeling/*_prefill.csv`
- `scenario_scoreboard.csv`
- `scenario_scoreboard_sorted_by_score_desc.csv`
- `scenario_scoreboard_sorted_by_score_asc.csv`
- `scenario_scoreboard_failures.csv`

レポート bundle は `eval/reports/run_YYYYMMDD_HHMMSS/` に保存され、次のファイルを含みます。

- `README.md`
- `RESULTS_AND_CONSIDERATIONS.md`
- `CRITERIA_RESULT_MAPPING.md`
- `summary.json`
- `scenario_report.html`

比較実行（`run_abcd_comparative.py`）時は、
`eval/reports/comparison_YYYYMMDD_HHMMSS/A` のように
comparison タイムスタンプ配下へ variant ごとに保存されます。

## 3) よく使うオプション

```bash
# 対象を個別指定
python run_eval_with_detailed_logs.py --scenarios s001 s005 s010

# 全自動シナリオを実行
python run_eval_with_detailed_logs.py --all-auto

# 進捗表示スタイル
python run_eval_with_detailed_logs.py --range s001-s030 --progress-style spinner
python run_eval_with_detailed_logs.py --range s001-s030 --progress-style dots
python run_eval_with_detailed_logs.py --range s001-s030 --progress-style minimal

# LLM judge を無効化
python run_eval_with_detailed_logs.py --range s001-s030 --no-llm-judge

# scoreboard 自動生成を無効化
python run_eval_with_detailed_logs.py --range s001-s030 --no-scoreboard
```

## 4) スコアの見方

- 列の意味: `SCOREBOARD_COLUMN_GUIDE.md`
- LLM 採点設定: `llm_judge/judge_config.yaml`

## 5) 関連ドキュメント

- スクリプト詳細: `scripts/README.md`
- LLM judge 詳細: `llm_judge/README.md`
- 手動ラベル付与: `error_analysis/MANUAL_LABELING_GUIDE.md`
- 評価設計原本: `eval_package.doc`
