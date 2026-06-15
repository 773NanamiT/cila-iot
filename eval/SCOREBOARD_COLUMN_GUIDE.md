# Scenario Scoreboard Column Guide

このファイルは `logs/<run>/scenario_scoreboard*.csv` の列定義を説明します。

## 対象ファイル

- `scenario_scoreboard.csv`
- `scenario_scoreboard_sorted_by_score_desc.csv`
- `scenario_scoreboard_sorted_by_score_asc.csv`
- `scenario_scoreboard_failures.csv`

## 列定義

### 基本情報

- `scenario`: シナリオID（例: `s001`）
- `scenario_name`: シナリオ名
- `scenario_type`: シナリオ種別（例: `single`, `multi`）
- `decision`: 最終判定（`ACCEPT` / `REJECT`）
- `execution_time_ms`: 実行時間（ミリ秒）

### ルール一致スコア（機械評価）

- `hard_match`: Hard 制約の `pred_hard == gold_hard` なら `1`、それ以外は `0`
- `soft_match`: Soft 制約の `pred_soft == gold_soft` なら `1`、それ以外は `0`
- `cons_match`: Consistency 制約の `pred_cons == gold_cons` なら `1`、それ以外は `0`
- `base_score_3`: `hard_match + soft_match + cons_match`（0〜3）

### LLM 評価スコア

- `llm_cons_total`: Consistency レビューの LLM 合計点
- `llm_cons_confidence`: Consistency レビューの信頼度（通常 0〜1）
- `llm_hard_total`: Hard レビューの LLM 合計点
- `llm_soft_total`: Soft レビューの LLM 合計点
- `llm_hard_soft_total`: `llm_hard_total + llm_soft_total`
- `llm_multi_total`: Multi-constraint レビューの LLM 合計点

注意:
- `llm_*_total` の配点は `llm_judge/judge_config.yaml` の rubric 設定に依存します。
- 該当レビュー結果が存在しない場合は `0.0` または空欄になります。

### LLM エラー分類

- `llm_cons_bucket`: Consistency の主エラーバケット
- `llm_cons_sub_error`: Consistency の下位エラー分類
- `llm_hard_bucket`: Hard の主エラーバケット
- `llm_hard_sub_error`: Hard の下位エラー分類
- `llm_soft_bucket`: Soft の主エラーバケット
- `llm_soft_sub_error`: Soft の下位エラー分類
- `llm_multi_bucket`: Multi の主エラーバケット
- `llm_multi_sub_error`: Multi の下位エラー分類

## 並び替え・抽出ファイルの意味

- `scenario_scoreboard_sorted_by_score_desc.csv`:
  - `base_score_3` 降順、同点時は `llm_hard_soft_total + llm_cons_total + llm_multi_total` 降順
- `scenario_scoreboard_sorted_by_score_asc.csv`:
  - 上記の逆順
- `scenario_scoreboard_failures.csv`:
  - 以下のいずれかを満たす行のみ抽出
  - `base_score_3 < 3`
  - `hard_match == 0`
  - `soft_match == 0`
  - `cons_match == 0`

## 実装ソース

列の生成ロジックは `scripts/build_scenario_scoreboard.py` を参照してください。
