# constraint-aware-iot-control 構成ガイド

このドキュメントは、リポジトリ配下のフォルダ責務を整理し、追加実装時の配置を明確にするためのガイドです。
全体像と再現手順はルート [`README.md`](../README.md) を参照してください。

## 1. トップレベル責務

- `src/cila/`: 本体ロジック（3 フェーズパイプライン、制約評価、最適化、設定、共通ユーティリティ）
- `eval/`: 論文実験に用いる評価パイプライン
  - `eval/scripts/`: 評価ランナー（`run_eval_with_detailed_logs.py`, `run_abcd_comparative.py`）と集計・レポート生成
  - `eval/llm_judge/`: 任意の LLM-as-judge 採点
  - `eval/error_analysis/`: 手動エラーラベリング用テンプレート
- `evaluation/`: アブレーションのバックエンド・プロンプト・データセット（[`evaluation/README.md`](../evaluation/README.md)）
  - `evaluation/evaluation_scenarios/auto_scenarios_sets/`: 160 シナリオの評価データセット
  - `evaluation/prompts/`: 整合性／ハード／ソフトのプロンプト（direct / CoT）
  - `evaluation/cli/ablation/`: LLM バックエンドの client（A/B 構成で `src/` から動的 import）
  - その他（`analysis/`, `metrics/`, `exporters/` など）: 結果集約・分析の補助ライブラリ
- `scripts/`: 単発の運用補助スクリプト（例：`run_scenario.py`）
- `tests/`: 本体テスト（`unit/`, `integration/`, `scenario/`, `scenario_checks/`）
- `docs/`: 実装ドキュメント（特に `docs/src_overview/` は `src/cila` の詳細説明）
- `paper_results/`: 論文の表を裏付ける集計結果（`metrics.json`・scoreboards）

## 2. 評価の入口

- 単一構成の評価: `eval/scripts/run_eval_with_detailed_logs.py`
- 4 構成（A/B/C/D）の比較（アブレーション）: `eval/scripts/run_abcd_comparative.py`
  （詳細は [`COMPARATIVE_EVALUATION_GUIDE.md`](../COMPARATIVE_EVALUATION_GUIDE.md)）
- 1 シナリオの簡易確認: `scripts/run_scenario.py`

評価データセットは `evaluation/evaluation_scenarios/auto_scenarios_sets/` を正とします。

## 3. 出力物の扱い

- 評価の出力は `eval/logs/`・`eval/reports/` に生成され、容量・再生成可能性のため `.gitignore` 済みです。
- 公開用に確定した集計結果のみ `paper_results/` に同梱しています。

## 4. 新規ファイルの配置ルール

- パイプライン本体の変更: `src/cila/`
- 評価ランナー・集計の追加: `eval/scripts/`
- アブレーション用プロンプト／バックエンドの追加: `evaluation/prompts/`・`evaluation/cli/ablation/`
- 結果分析ロジック: `evaluation/analysis/` ほか `evaluation/*`
- 単発の運用スクリプト: `scripts/`
- 恒久ドキュメント: `docs/`（実装詳細は `docs/src_overview/`）
