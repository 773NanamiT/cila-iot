# Constraint-Aware LLM Agent v5 Eval 統合マスターガイド

この文書は、`eval` で実施している内容、評価方法、実行手順、出力物、比較実験、運用手順を1つに統合した総合ガイドです。

## 1. 目的と対象

- 目的: 評価実験を再現可能に実行し、機械評価・LLM評価・手動レビューを一貫して管理する
- 対象: `constraint-aware-iot-control/eval` 配下の評価運用
- 主な利用者: 実験実行者、分析担当、レポート作成担当

## 2. 評価の全体像

評価は以下を一連で実施します。

1. シナリオを実行して詳細ログを生成
2. Hard/Soft/Consistency の機械評価を集計
3. 必要に応じて LLM judge で rubric 採点
4. scenario scoreboard と可視化レポートを生成
5. 手動レビューで誤り分類と補正を実施
6. 実行結果を report bundle として出力

## 3. 最短実行

作業ディレクトリ: `constraint-aware-iot-control/eval/scripts`

```bash
python run_eval_with_detailed_logs.py --range s001-s030
```

可視化まで同時実行:

```bash
python run_eval_with_detailed_logs.py --range s001-s030 --visualize
```

全自動シナリオ:

```bash
python run_eval_with_detailed_logs.py --all-auto
```

## 4. 実行スクリプトの役割

- `run_eval_with_detailed_logs.py`
  - 評価実行のメインエントリ
  - `run_summary.csv`、`metrics.json`、`scenarios/*.json`、ログ、prefill CSV を生成
  - オプションで LLM judge、scoreboard、可視化を実行
- `build_scenario_scoreboard.py`
  - シナリオ単位の評価一覧CSVを生成
- `build_visualizations.py`
  - 分布図・一致率図・HTMLレポートを生成
- `build_run_report.py`
  - `eval/reports/run_*` の bundle を生成
- `run_abcd_comparative.py`
  - A/B/C/D を同一条件で順次実行し比較結果を生成
- `run_and_compare_scenarios.py`
  - 指定シナリオの gold/pred 比較CSVを生成
- `aggregate_error_analysis.py`
  - 誤り分析CSVを集計し主要指標を出力

## 5. 評価方法

### 5.1 機械評価（ルール一致）

- 指標:
  - `hard_match` = `pred_hard == gold_hard`
  - `soft_match` = `pred_soft == gold_soft`
  - `cons_match` = `pred_cons == gold_cons`
  - `base_score_3` = `hard_match + soft_match + cons_match` (0-3)
- 集計:
  - `metrics.json` に混同行列と Precision/Recall/F1 を保存
  - `run_summary.csv` にシナリオ別結果と実行時間を保存

機械評価の判定基準は以下です。

- `hard_match`: 一致なら `1`、不一致なら `0`
- `soft_match`: 一致なら `1`、不一致なら `0`
- `cons_match`: 一致なら `1`、不一致なら `0`
- `base_score_3`:
  - `3`: Hard/Soft/Consistency すべて一致
  - `2`: 3項目中2項目一致
  - `1`: 3項目中1項目一致
  - `0`: すべて不一致

### 5.2 LLM judge（rubric 採点）

- 目的: 手動でしか埋めにくい項目を一次採点
- 設定: `eval/llm_judge/judge_config.yaml`
- 実行: `run_llm_judge.py`（通常は `run_eval_with_detailed_logs.py` から自動呼び出し）
- 出力:
  - `llm_<key>`
  - `llm_total`
  - `llm_confidence`
  - `llm_judge_comment`
  - `llm_error`

#### Consistency Review Rubric（`consistency_review`）

- `CR1` (max 3): 矛盾根拠の明確性
- `CR2` (max 3): Hard/Softとの役割分離
- `CR3` (max 3): 過剰推論の抑制度
- `CR4` (max 3): 説明可能性
- 合計満点: 12

追加出力キー:

- `fp_type`
- `rooted_in_understanding`
- `error_bucket`
- `sub_error`
- `likely_root_cause`
- `fix_priority`
- `fix_hint`
- `comment`

#### Hard/Soft Review Rubric（`hard_soft_review`）

- `UR1` (max 2): Device extraction
- `UR2` (max 2): Action extraction
- `UR3` (max 2): Conditional phrase extraction
- `UR4` (max 2): Situation-dependent interpretation
- `UR5` (max 2): Information preservation for downstream reasoning
- 合計満点: 10

追加出力キー:

- `rooted_in_understanding`
- `error_bucket`
- `sub_error`
- `likely_root_cause`
- `fix_priority`
- `fix_hint`
- `comment`

#### Multi-constraint Review Rubric（`multi_constraint_review`）

- `MR1` (max 3): 複数違反の網羅性
- `MR2` (max 3): 制約優先順位の妥当性
- `MR3` (max 3): 判定の一貫性
- `MR4` (max 3): 説明の整理性
- 合計満点: 12

追加出力キー:

- `error_bucket`
- `sub_error`
- `likely_root_cause`
- `fix_priority`
- `fix_hint`
- `comment`

### 5.3 手動レビュー（最終確定）

- 入力ファイル:
  - `manual_labeling/error_analysis_consistency_review_prefill.csv`
  - `manual_labeling/error_analysis_hard_soft_review_prefill.csv`
  - `manual_labeling/multi_constraint_review_prefill.csv`
- 原則:
  - `auto_*` は提案値
  - 最終ラベルは手動列（`*_manual` など）を優先

手動記入列の評価基準（何を埋めるか）は以下です。

- Consistency 用 `error_analysis_consistency_review_prefill.csv`
  - 採点列: `cr1`, `cr2`, `cr3`, `cr4`
  - 原因・対策: `primary_cause`, `fix_hint`
  - エラー分類確定: `error_bucket_manual`, `sub_error_manual`
  - 補足: `review_notes`

- Hard/Soft 用 `error_analysis_hard_soft_review_prefill.csv`
  - 採点列: `ur1`, `ur2`, `ur3`, `ur4`, `ur5`
  - 原因リンク: `rooted_in_understanding`
  - 改善方針: `fix_hint`
  - エラー分類確定: `error_bucket_manual`, `sub_error_manual`
  - 補足: `review_notes`

- Multi-constraint 用 `multi_constraint_review_prefill.csv`
  - 採点列: `mr1`, `mr2`, `mr3`, `mr4`
  - 要約: `summary`
  - エラー分類確定: `error_bucket_manual`, `sub_error_manual`
  - 補足: `review_notes`

共通ルール:

- `auto_*` は補助情報であり、確定ラベルではない
- 最終判定は手動記入列を優先
- 根拠確認は `scenarios/sXXX.json` と `stdout/sXXX.log` を参照

### 5.4 Scenario Scoreboard の全評価項目と基準

`scenario_scoreboard*.csv` で使う項目と基準は以下です。

基本情報:

- `scenario`: シナリオID
- `scenario_name`: シナリオ名
- `scenario_type`: シナリオ種別（例: `single`, `multi`）
- `decision`: 最終判定（`ACCEPT` / `REJECT`）
- `execution_time_ms`: 実行時間（ms）

機械評価:

- `hard_match`: `pred_hard == gold_hard` なら `1`、それ以外 `0`
- `soft_match`: `pred_soft == gold_soft` なら `1`、それ以外 `0`
- `cons_match`: `pred_cons == gold_cons` なら `1`、それ以外 `0`
- `base_score_3`: `hard_match + soft_match + cons_match`（0-3）

LLM 評価スコア:

- `llm_cons_total`: Consistency レビューの合計点
- `llm_cons_confidence`: Consistency レビューの信頼度（通常 0-1）
- `llm_hard_total`: Hard レビューの合計点
- `llm_soft_total`: Soft レビューの合計点
- `llm_hard_soft_total`: `llm_hard_total + llm_soft_total`
- `llm_multi_total`: Multi-constraint レビューの合計点

LLM エラー分類:

- `llm_cons_bucket`, `llm_cons_sub_error`
- `llm_hard_bucket`, `llm_hard_sub_error`
- `llm_soft_bucket`, `llm_soft_sub_error`
- `llm_multi_bucket`, `llm_multi_sub_error`

並び替え・抽出基準:

- `scenario_scoreboard_sorted_by_score_desc.csv`
  - `base_score_3` 降順
  - 同点時は `llm_hard_soft_total + llm_cons_total + llm_multi_total` 降順
- `scenario_scoreboard_sorted_by_score_asc.csv`
  - 上記の逆順
- `scenario_scoreboard_failures.csv`
  - `base_score_3 < 3` または `hard_match == 0` または `soft_match == 0` または `cons_match == 0`

## 6. 出力物と保存先

### 6.1 単体実行

- ログ: `eval/logs/run_YYYYMMDD_HHMMSS/`
- 主な出力:
  - `run_summary.csv`
  - `metrics.json`
  - `scenarios/*.json`
  - `stdout/*.log`, `stderr/*.log`
  - `manual_labeling/*_prefill.csv`
  - `scenario_scoreboard*.csv`
  - 可視化画像と `scenario_report.html`（`--visualize` 時）

### 6.2 レポート bundle

- 保存先: `eval/reports/run_YYYYMMDD_HHMMSS/`
- 構成:
  - `README.md`
  - `RESULTS_AND_CONSIDERATIONS.md`
  - `CRITERIA_RESULT_MAPPING.md`
  - `summary.json`
  - `scenario_report.html`

## 7. A/B/C/D 比較実験

比較実行:

```bash
python run_abcd_comparative.py --all-auto --visualize
```

比較出力（例）:

- `eval/logs/comparative/comparison_YYYYMMDD_HHMMSS/`
  - `comparison_summary.csv`
  - `comparison_matrix.csv`
  - `comparison_metrics.json`
  - `comparison_manifest.json`
  - `A/`, `B/`, `C/`, `D/` の各詳細結果

比較レポート:

- `eval/reports/comparison_YYYYMMDD_HHMMSS/<variant>/...`

## 8. 判定・読み取りの実務ルール

1. まず `metrics.json` で全体傾向を確認
2. 次に `scenario_scoreboard_failures.csv` で失敗ケースを抽出
3. 抽出ケースを `scenarios/sXXX.json` と `stdout/sXXX.log` で根拠確認
4. 必要に応じて manual labeling を更新
5. 最後に reports 配下で考察文書を更新

## 9. よく使うコマンド

```bash
# 範囲実行
python run_eval_with_detailed_logs.py --range s001-s030

# 個別シナリオ
python run_eval_with_detailed_logs.py --scenarios s001 s005 s010

# LLM judge 無効
python run_eval_with_detailed_logs.py --range s001-s030 --no-llm-judge

# scoreboard 自動生成無効
python run_eval_with_detailed_logs.py --range s001-s030 --no-scoreboard

# 進捗表示スタイル
python run_eval_with_detailed_logs.py --range s001-s030 --progress-style spinner
```

## 10. 関連ドキュメント（正本）

- 実行ハブ: `eval/README.md`
- スクリプト詳細: `eval/scripts/README.md`
- 列定義: `eval/SCOREBOARD_COLUMN_GUIDE.md`
- LLM judge: `eval/llm_judge/README.md`
- 手動レビュー: `eval/error_analysis/MANUAL_LABELING_GUIDE.md`
- 誤り分析運用: `eval/error_analysis/README.md`
- 制約評価方式の背景: `CONSTRAINT_EVALUATION_METHOD.md`
- 比較実験方式の背景: `COMPARATIVE_EVALUATION_GUIDE.md`

## 11. 補足

- 一部ドキュメントに旧バージョン表記（例: v3/v4 パス）が含まれる場合があります。
- 実運用時は常に `constraint-aware-iot-control` 配下の実ファイルを正として参照してください。