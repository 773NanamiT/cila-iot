# Phase 3（Adjustment / Optimization）実装詳細

このドキュメントは、Round 3 の実装を「どのコンポーネントが、何を入力に、何を出力し、LLM をどう使っているか」という観点で整理した詳細版です。

## 1. 対象ファイル

- src/cila/agent/orchestration/pipeline.py
- src/cila/agent/optimization/adjustment_request_agent.py
- src/cila/agent/optimization/recommendation_agent.py
- src/cila/agent/optimization/recursive_optimization_agent.py
- src/cila/agent/optimization/plan_selector.py
- src/cila/agent/optimization/best_proposal_selector.py
- src/cila/resolution/general/resolver.py
- src/cila/resolution/combined/resolver.py
- src/cila/utils/llm_adapter.py

## 2. Round 3 の全体フロー

```mermaid
flowchart TD
    D[DecisionMsg from Round2] -->|ADJUST/REJECT| AR[AdjustmentRequestAgent]
    AR --> AS[AdjustSpecMsg]

    AS --> R1[RecommendationAgent]
    AS --> R2[HeuristicRecommendationAgent]
    R1 --> CANDS[CandidatePlanMsg[]]
    R2 --> CANDS

    CANDS --> RO[RecursiveOptimizationAgent]
    RO --> IT[OptimizationIterationMsg[]]

    IT --> BP[BestProposalSelector]
    CANDS --> BP
    BP --> SEL[Selected Candidate + Reason]

    SEL --> OUT[Final natural-language recommendation]
```

重要ポイント:

- Round 2 が ACCEPT の場合は Round 3 をスキップ
- ADJUST と REJECT の場合のみ Round 3 を実行
- 最終出力は自然言語調整提案を優先し、実行コマンドは空配列にする設計

## 3. pipeline 側の分岐ロジック

pipeline の主要分岐:

1. Round 2 で `DecisionMsg.decision` を得る
2. `ACCEPT`:
   - 元のパース済みコマンドを採用
   - Round 3 は実行しない
3. `ADJUST` または `REJECT`:
   - AdjustmentRequestAgent を実行
   - Recommendation 系で候補案生成
   - RecursiveOptimizationAgent で再評価ループ
   - BestProposalSelector で最終提案を選択
   - `result.adjustment_spec.final_recommendation` を構築

最終状態の扱い:

- ADJUST: `result.rejected = False`
- REJECT: `result.rejected = True`
- どちらも `result.final_command = None`（自然言語提案を返す）

## 4. AdjustmentRequestAgent の詳細

役割:

- Round 2 の制約違反レポートを、調整仕様 `AdjustSpecMsg` に変換

内部処理:

1. Blackboard から `user_command`, `intent`, `env`, `states` を抽出
2. `ThreadPoolExecutor(max_workers=3)` で Resolver を並列実行
   - HardConstraintResolverAgent
   - SoftConstraintResolverAgent
   - ConsistencyConstraintResolverAgent
3. `_integrate_results()` で優先度統合
   - 優先度: Hard > Cons > Soft
4. `final_adjustment` を `adjustment_goals` に格納

統合タイプ例:

- `hard_only`
- `soft_only`
- `cons_only`
- `hard_with_cons`
- `all_combined`
- `no_adjustment_needed`

## 5. RecommendationAgent の詳細

役割:

- `AdjustSpecMsg.adjustment_goals` の提案群を `CandidatePlanMsg` に変換

処理:

1. `adjustment_proposals` または `alternatives` を取得
2. 各提案 dict を CandidatePlanMsg にマッピング
3. rationale は `rationale > description > proposal > suggestion` の順で採用

フォールバック:

- 提案が空、または変換失敗時は 3 種の固定候補を生成
  - `fallback_safety`
  - `fallback_balanced`
  - `fallback_efficiency`

## 6. RecursiveOptimizationAgent の詳細

役割:

- 候補案を反復的に改善して再評価する

処理:

1. Blackboard からユーザ要求・意図・環境を抽出
2. 複数候補がある場合は最初の1件のみを対象に最大3回反復
3. 各反復で `suggest_general_resolution(...)` を呼び出して改善提案取得
4. Round 2 の ConstraintReasoningAgent を再実行し再評価
5. ConstraintAdjudicator で再評価結果を統合
6. 以下を Blackboard へ publish
   - DiscussionEntryMsg
   - AdjustmentFeedbackMsg
   - ReEvaluationBundleMsg
   - OptimizationIterationMsg

注意点:

- 再評価時に `task_spec` を再投入しているため、現状は候補ごとの commands 差分を直接評価に反映しない実装
- LLM 呼び出し失敗時は既存 commands を使って継続

## 7. PlanSelector の詳細

役割:

- 複数候補から最終案を選び `FinalCommandMsg` と `RationaleMsg` を生成

LLM 経路:

1. 候補を `suggestions` 配列へ整形
2. `suggest_combined_resolution(...)` を呼び出し
3. 返却された `selected_plan_id` と `rationale` で選択

実装上の注意:

- `suggest_combined_resolution` の返却形式が `{ "final_proposal": ... }` のため、`selected_plan_id` が得られず LLM 選択が成立しない可能性がある
- この場合は例外経由でフォールバックへ遷移

フォールバック:

- RankerAgent で重み付きスコアリング
- hard 可否を最優先し、soft スコアと整合性ペナルティで順位付け

## 8. BestProposalSelector の詳細（pipeline 側の最終選択）

役割:

- `OptimizationIterationMsg` と `CandidatePlanMsg` から最終提示候補を決定

選択戦略:

- REJECT:
  - 制約を満たしつつ元コマンドと異なる案を優先
- ADJUST:
  - 制約満足度が高い案を優先

比較軸（優先順）:

1. hard 可否
2. soft 満足
3. consistency severity（none/minor が優先）

## 9. Phase 3 における LLM 呼び出し位置

### 9.1 general resolver（反復改善）

- 関数: `suggest_general_resolution`
- 流れ:
  1. `build_general_prompt`
  2. few-shot 付与
  3. `call_general_llm(messages)`
  4. `parse_general_resolution_reply`

### 9.2 combined resolver（最終統合）

- 関数: `suggest_combined_resolution`
- 流れ:
  1. `build_combined_prompt`
  2. few-shot 付与
  3. `call_combined_llm(messages)`
  4. `_normalize_reply`

### 9.3 共通 LLM アダプタ

- `call_llm(...)` は OpenAI Chat Completions を利用
- API キー未設定や API エラー時は例外を返し、呼び出し元がフォールバック

## 10. 入出力マップ（要約）

- 入力:
  - DecisionMsg, ConstraintReportMsg, AdjustSpecMsg
  - 候補案群（CandidatePlanMsg[]）
  - 環境情報・状態・意図（Blackboard 経由）
- 中間出力:
  - OptimizationIterationMsg[]
  - DiscussionEntryMsg, AdjustmentFeedbackMsg, ReEvaluationBundleMsg
- 最終出力:
  - FinalCommandMsg（ただし commands は空で自然言語提案主体）
  - RationaleMsg
  - PipelineResult.adjustment_spec.final_recommendation

## 11. 実装上の読み方（確認順）

1. pipeline の Round 3 分岐
2. AdjustmentRequestAgent の統合タイプ
3. RecommendationAgent の変換とフォールバック
4. RecursiveOptimizationAgent の再評価ループ
5. BestProposalSelector の決定規則
6. PlanSelector の LLM 経路と Ranker フォールバック

この順で読むと、Round 3 の設計意図と実際の挙動差分を把握しやすいです。
