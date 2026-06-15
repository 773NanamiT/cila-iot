# Manual Labeling Guide

このガイドは、`eval/scripts/run_eval_with_detailed_logs.py` 実行後に生成される
`eval/logs/<run_name>/manual_labeling/*.csv` を手動で埋めるための手順です。

## 1. どこに何が出るか

実行後に以下が生成されます。

- `manual_labeling/error_analysis_consistency_review_prefill.csv`
- `manual_labeling/error_analysis_hard_soft_review_prefill.csv`
- `manual_labeling/multi_constraint_review_prefill.csv`

これらは自動推定済みの列（`auto_*`）と、手動記入列（`*_manual` や rubric列）を含みます。

## 2. 手動記入が必要な列

### A. Consistencyレビュー

対象: `error_analysis_consistency_review_prefill.csv`

手動記入列:

- `cr1`, `cr2`, `cr3`, `cr4`
- `primary_cause`, `fix_hint`
- `error_bucket_manual`, `sub_error_manual`
- `review_notes`

補助列（自動生成）:

- `auto_error_bucket`
- `auto_sub_error_hint`
- `consistency_reason_summary`
- `consistency_conflict_type`, `consistency_conflict_flag`

### B. Hard/Softレビュー

対象: `error_analysis_hard_soft_review_prefill.csv`

手動記入列:

- `ur1`, `ur2`, `ur3`, `ur4`, `ur5`
- `rooted_in_understanding`
- `fix_hint`
- `error_bucket_manual`, `sub_error_manual`
- `review_notes`

補助列（自動生成）:

- `auto_error_bucket`
- `gold_rule_ids`, `pred_rule_ids`

### C. Multi-constraintレビュー

対象: `multi_constraint_review_prefill.csv`

手動記入列:

- `mr1`, `mr2`, `mr3`, `mr4`
- `summary`
- `error_bucket_manual`, `sub_error_manual`
- `review_notes`

補助列（自動生成）:

- `missed_constraints`, `false_positives`
- `auto_error_bucket`

## 3. 推奨の作業順

1. `run_summary.csv` で誤りケースをざっと確認
2. `scenarios/sXXX.json` と `stdout/sXXX.log` で根拠確認
3. `manual_labeling/*.csv` の手動列を記入
4. 必要なら `eval/error_analysis/` の正式CSVへ転記

## 4. 注意点

- `auto_*` 列は提案であり確定ラベルではありません。
- 最終ラベルは `*_manual` 列を優先してください。
- Consistencyの理由比較には `consistency_reason_summary` を使ってください。
