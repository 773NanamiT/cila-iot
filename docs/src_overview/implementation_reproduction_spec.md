# Constraint-Aware LLM Agent 再実装仕様書（論文記述レベル）

本書は、Constraint-Aware LLM Agent の現行実装とほぼ同等の挙動を、本文だけを参照して再構築できることを目的とした再実装仕様である。  
対象読者は、研究実装を新規に立ち上げる開発者、または実験再現性を重視する研究者である。

---

## 0. 実装ゴール

再実装の最終ゴールを以下で定義する。

1. 自然言語要求を 3 フェーズで処理するパイプラインを持つこと
2. Hard / Soft / Consistency の 3 系統制約を分離評価できること
3. 判定結果が ACCEPT / REJECT / ADJUST の 3 値に集約されること
4. ADJUST の場合に候補案生成と再評価ループを実行できること
5. 中間メッセージと最終結果をトレース可能な形式で保持すること

この 5 条件を満たせば、「主要挙動においてほぼ同等」と見なす。

---

## 1. 推奨ディレクトリ構成

最小構成は以下とする。

```text
project_root/
├── main.py
├── src/cila/
│   ├── agent/
│   │   ├── blackboard/
│   │   │   ├── blackboard.py
│   │   │   └── messages.py
│   │   ├── understanding/
│   │   │   ├── user_request_agent.py
│   │   │   ├── context_collector_agent.py
│   │   │   ├── command_parser_agent.py
│   │   │   ├── intent_extractor_agent.py
│   │   │   └── understanding_aggregator.py
│   │   ├── constraint_reasoning/
│   │   │   ├── hard_constraint_agent.py
│   │   │   ├── soft_constraint_agent.py
│   │   │   ├── cons_constraint_agent.py
│   │   │   ├── constraint_reasoning_agent.py
│   │   │   └── constraint_adjudicator.py
│   │   ├── optimization/
│   │   │   ├── adjustment_request_agent.py
│   │   │   ├── recommendation_agent.py
│   │   │   ├── heuristic_recommendation_agent.py
│   │   │   ├── recursive_optimization_agent.py
│   │   │   └── plan_selector.py
│   │   └── orchestration/
│   │       └── pipeline.py
│   ├── constraints/
│   │   ├── hard/
│   │   │   ├── evaluator.py
│   │   │   └── tool.py
│   │   ├── soft/
│   │   │   ├── evaluator.py
│   │   │   └── tool.py
│   │   └── consistency/
│   │       └── detector.py
│   ├── config/
│   │   ├── devices.yaml
│   │   ├── env.yaml
│   │   ├── states.yaml
│   │   └── rules/
│   │       ├── hard_rules.yaml
│   │       └── soft_rules.yaml
│   └── utils/
│       └── llm_adapter.py
└── tests/
```

---

## 2. コアデータモデル（必須）

再実装で重要なのは、フェーズ間で交換するメッセージ契約である。Pydantic などの型検証ライブラリ利用を推奨する。

### 2.1 BaseMessage

必須フィールド:

- `message_id: str` UUID
- `trace_id: str` リクエスト単位の追跡 ID
- `producer: str` 生成エージェント名
- `timestamp: datetime`
- `round: int` 1:Understanding, 2:Constraint, 3:Optimization, 4:Finalize
- `confidence: float` 0.0 から 1.0

### 2.2 Round 1 メッセージ

- `RequestMsg(raw_request, metadata)`
- `NormalizedReqMsg(normalized_text, clarifications, detected_prohibitions)`
- `ContextMsg(device_list, environment_state, device_states, user_permissions, constraints)`
- `ParsedCmdMsg(commands, command_format, parsing_notes)`
- `IntentMsg(primary_goal, secondary_goals, priorities, constraints_from_intent)`
- `TaskSpecMsg(normalized_request, parsed_commands, intent, context, consistency_check, readiness_to_evaluate)`

### 2.3 Round 2 メッセージ

- `HardReportMsg(violations, is_feasible, severity_scores)`
- `SoftReportMsg(is_satisfied, violations, improvement_opportunities)`
- `ConsReportMsg(inconsistencies, severity_level, suggestions)`
- `DecisionMsg(decision, rationale, primary_reason, hard_satisfied, soft_satisfied, consistency_satisfied)`
- `ConstraintReportMsg(hard_report, soft_report, cons_report, decision, recommended_adjustments)`

### 2.4 Round 3 メッセージ

- `AdjustSpecMsg(violations_to_resolve, adjustment_goals, constraints_to_satisfy, search_space_size)`
- `CandidatePlanMsg(plan_id, commands, rationale, estimated_hard_satisfaction, estimated_soft_score, estimated_consistency_level)`
- `OptimizationIterationMsg(iteration_number, candidate_plan, re_evaluation_result, improvement_delta, is_feasible)`
- `FinalCommandMsg(commands, plan_id, selection_rationale, confidence_in_solution)`
- `RationaleMsg(full_explanation, key_decisions, trade_offs, alternative_considered)`

### 2.5 Final メッセージ

- `PipelineResultMsg(request_id, final_command, rejected, rejection_reason, constraint_report, rationale, proposals, trace_log, execution_time_ms, success)`

---

## 3. Blackboard 実装要件

Blackboard はメッセージバス兼ストアである。最低限以下の API を持つこと。

```python
class Blackboard:
    def publish(self, msg: BaseMessage) -> None: ...
    def read(self, message_type: str, trace_id: str): ...
    def read_all(self, trace_id: str): ...
    def log_agent_execution(self, agent_name: str, round_no: int, details: dict, duration_ms: float) -> None: ...
```

推奨仕様:

- `storage[(trace_id, message_type)] -> latest_message`
- `history[trace_id] -> list[BaseMessage]`
- `trace_entries[trace_id] -> list[TraceLogEntry]`

これにより、最新値アクセスと監査用途の履歴保持を両立できる。

---

## 4. パイプライン制御（最重要）

`CILAPipeline.execute(...)` の推奨シグネチャを以下に示す。

```python
def execute(
    self,
    user_command: str,
    env: dict | None = None,
    states: dict | None = None,
    critical_rules: list | None = None,
    flexible_rules: list | None = None,
    prompt_module_flexible: str | None = None,
    prompt_module_conflict: str | None = None,
    devices_file: str | None = None,
    test_mode: bool = False,
) -> PipelineResult:
    ...
```

### 4.1 実行アルゴリズム

```text
1. trace_id, request_id を生成
2. Round 1 実行
   - UserRequestAgent
   - ContextCollectorAgent
   - CommandParserAgent
   - IntentExtractorAgent
   - UnderstandingAggregator -> TaskSpecMsg
3. Round 2 実行
   - ConstraintReasoningAgent.evaluate(TaskSpecMsg)
   - HardReport, SoftReport, ConsReport を得る
   - ConstraintAdjudicator.adjudicate(...) -> DecisionMsg, ConstraintReportMsg
4. Decision 分岐
   - ACCEPT: FinalCommand を生成して終了
   - REJECT: rejection_reason を設定して終了
   - ADJUST: Round 3 に進む
5. Round 3 実行
   - AdjustmentRequestAgent で AdjustSpec を作成
   - RecommendationAgent + HeuristicRecommendationAgent で候補生成
   - RecursiveOptimizationAgent で再評価ループ
   - PlanSelector で最終候補を選択
6. PipelineResult を組み立て、trace/log/timing を埋めて返す
```

---

## 5. ConstraintAdjudicator の厳密ルール

再実装時の判定ルールは以下を固定する。

1. `hard_report.is_feasible == False` のとき `decision = REJECT`
2. それ以外で、`soft_report.is_satisfied == True` かつ `cons_report.severity_level in {none, minor}` のとき `decision = ACCEPT`
3. 上記以外は `decision = ADJUST`

このルールを変更するとシステム挙動が大きく変わるため、比較実験時も固定を推奨する。

---

## 6. ConstraintReasoning の実装方針

### 6.1 Hard

- 入力: device/action/context/rules
- 出力: violations(list), is_feasible(bool)
- 原則: 1 件でも違反があれば `is_feasible = False`

### 6.2 Soft

- 入力: device/action/context/rules
- 出力: violations(list), is_satisfied(bool), improvement_opportunities(list)
- 原則: 1 件でも違反があれば `is_satisfied = False`

### 6.3 Consistency

- 入力: user_command + context + optional prompt modules
- 出力: inconsistencies(list), severity_level(str), suggestions(list)
- 原則: inconsistencies が空なら `severity_level = none`

---

## 7. Optimization の再評価ループ

`RecursiveOptimizationAgent.optimize(...)` は以下仕様に従う。

### 7.1 入力

- candidates: `list[CandidatePlanMsg]`
- constraint_reasoning_agent: 再評価に利用
- task_spec: Round 1 の統合仕様

### 7.2 ループ仕様

- 既定 `max_iterations = 3`
- 候補が複数ある場合は先頭候補のみ反復改善（LLM 呼び出し過多を回避）
- 各反復で:
  1. 改善提案を生成
  2. `task_spec.parsed_commands.commands` を改善案で差し替え
  3. Round 2 再評価
  4. `OptimizationIterationMsg` を publish
  5. `DiscussionEntryMsg`, `AdjustmentFeedbackMsg`, `ReEvaluationBundleMsg` を付随記録

### 7.3 停止条件

実装簡易化のため、既定は「反復回数で停止」でよい。改善版では以下を追加可能。

- 連続 2 回で改善量が 0 のとき停止
- hard feasible かつ soft satisfied かつ consistency <= minor で早期停止

---

## 8. 推奨する最小実装コード骨格

```python
class CILAPipeline:
    def __init__(self):
        self.blackboard = Blackboard()
        self.user_request_agent = UserRequestAgent()
        self.context_collector_agent = ContextCollectorAgent()
        self.command_parser_agent = CommandParserAgent()
        self.intent_extractor_agent = IntentExtractorAgent()
        self.understanding_aggregator = UnderstandingAggregator()
        self.constraint_reasoning_agent = ConstraintReasoningAgent()
        self.constraint_adjudicator = ConstraintAdjudicator()
        self.adjustment_request_agent = AdjustmentRequestAgent()
        self.recommendation_agent = RecommendationAgent()
        self.heuristic_agent = HeuristicRecommendationAgent()
        self.recursive_optimizer = RecursiveOptimizationAgent()
        self.plan_selector = PlanSelector()

    def execute(self, user_command: str, **kwargs) -> PipelineResult:
        # 1) Round1
        # 2) Round2
        # 3) decision branch
        # 4) Round3 if ADJUST
        # 5) finalize
        ...
```

---

## 9. 結果オブジェクト互換仕様

`PipelineResult` には最低限以下を含める。

- `success: bool`
- `rejected: bool`
- `final_command: dict | None`
- `rejection_reason: str | None`
- `constraint_report: dict | None`
- `rationale: str | None`
- `trace_entries: list[dict]`
- `layer_timings: dict[str, float]`
- `execution_time_ms: float`
- `user_command`, `parsed_commands`, `intent`, `adjustment_spec`

CSV 出力や評価スクリプト互換のため、`to_dict()` で JSON 直列化しやすい形にする。

---

## 10. 設定ファイル仕様

最低限以下を YAML で持つ。

- `devices.yaml`: デバイス種別、可用性、操作可能アクション
- `states.yaml`: 取得可能状態の型とデフォルト
- `env.yaml`: 環境パラメータ（時間、外気、在室など）
- `rules/hard_rules.yaml`: 安全・禁止・物理制約
- `rules/soft_rules.yaml`: 嗜好・快適性・省エネ

設計原則:

- ルール変更はコード編集不要で反映できること
- 実験時は設定スナップショットを保存して再現性を確保すること

---

## 11. テスト受け入れ基準

### 11.1 必須シナリオ

1. Hard 違反ケース
   - 期待: `decision=REJECT`, `rejected=True`, `final_command=None`
2. Soft のみ違反ケース
   - 期待: `decision=ADJUST`, 調整案が生成される
3. 整合性違反ケース
   - 期待: `decision=ADJUST`, consistency suggestions が出力される
4. 完全適合ケース
   - 期待: `decision=ACCEPT`, `final_command` が生成される

### 11.2 回帰テスト項目

- 1 件違反時の二値判定が崩れていないこと
- `severity_level=none` の条件が inconsistencies 空判定と一致すること
- `PipelineResult.to_dict()` のキー互換性が維持されること

---

## 12. 実装手順（推奨順）

1. `messages.py` と `blackboard.py` を先に確定
2. Round 1 エージェント群を作成し `TaskSpecMsg` を返せるようにする
3. Hard/Soft/Consistency の evaluator と report 生成を作る
4. `ConstraintAdjudicator` を接続し 3 値判定を固定する
5. `CILAPipeline.execute()` を直列で完成させる
6. Adjustment 系エージェントを追加し ADJUST フローを有効化する
7. Recursive optimization と plan selection を追加する
8. trace と timing を埋め、`PipelineResult` を完成させる
9. 評価スクリプト接続と CSV 出力互換を確認する

---

## 13. 同等性確認チェックリスト

- [ ] 3 フェーズ構成が分離されている
- [ ] Blackboard 経由で中間メッセージが追跡可能
- [ ] Hard/Soft/Consistency が独立に評価される
- [ ] ACCEPT/REJECT/ADJUST の判定が再現される
- [ ] ADJUST 時に候補生成と再評価ループが動作する
- [ ] 結果オブジェクトが評価基盤に渡せる JSON 形状を持つ

上記 6 条件を満たす場合、Constraint-Aware LLM Agent の現行実装に対して機能的に近い再実装と判断できる。

---

## 14. 関連文書

- 全体概要: [README.md](README.md)
- 初学者向け: [implementation_overview_beginner.md](implementation_overview_beginner.md)
- 研究者向け解説: [implementation_overview_researcher.md](implementation_overview_researcher.md)
- Hard/Soft ツール詳細: [constraint_tool_calling_detail.md](constraint_tool_calling_detail.md)
- Phase 3 詳細: [phase3_optimization_detail.md](phase3_optimization_detail.md)
