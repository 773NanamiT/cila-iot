# Error Analysis for Constraint-Aware LLM Agent Evaluation

このディレクトリは、`eval_package.doc` の指針に基づき、Constraint-Aware LLM Agent 評価の誤り分析・rubric 評価・複数制約違反分析のためのファイル群を格納します。

## ファイル一覧

- error_analysis_consistency_fp.csv: Consistency FP ケースの詳細分析
- error_analysis_hard_soft_fn.csv: Hard/Soft FN ケースの詳細分析
- multi_constraint_review.csv: 複数制約違反ケースの定性評価

## 運用手順

1. 評価出力から該当ケースを抽出し、各CSVに記録する
2. rubric 評価や分類は `eval_package.doc` の定義に従う
3. 集計・可視化は必要に応じて notebooks や scripts で実施
