# `src/cila` 入出力一覧

このファイルは、`src/cila` 配下の主要コンポーネントが何を受け取り、何を出力するかを整理したものです。

## 1. Understanding フェーズ

| コンポーネント | 入力 | 出力 | 役割 |
| --- | --- | --- | --- |
| `UserRequestAgent` | ユーザー自然言語要求 | `RequestMsg`, `NormalizedReqMsg` | 要求の正規化と簡易解釈 |
| `ContextCollectorAgent` | `env`, `states` | `ContextMsg` | 環境・機器状態の収集 |
| `CommandParserAgent` | ユーザー自然言語要求 | `ParsedCmdMsg` | デバイスとアクションの抽出 |
| `IntentExtractorAgent` | 正規化済み要求 | `IntentMsg` | 意図、優先度、補助目標の抽出 |
| `UnderstandingAggregator` | Blackboard 上の Round 1 メッセージ | `TaskSpecMsg` | Round 2 に渡す統合仕様の生成 |

## 2. Constraint Reasoning フェーズ

| コンポーネント | 入力 | 出力 | 役割 |
| --- | --- | --- | --- |
| `HardConstraintAgent` | `TaskSpecMsg`, hard rules | `HardReportMsg` | ハード制約の違反検出 |
| `SoftConstraintAgent` | `TaskSpecMsg`, soft rules | `SoftReportMsg` | ソフト制約の違反検出 |
| `ConsConstraintAgent` | `TaskSpecMsg`, flexible rules, Blackboard 履歴 | `ConsReportMsg` | 整合性違反の検出 |
| `ConstraintReasoningAgent` | 3 つの制約レポート | 3 レポートの統合結果 | 各エージェントの実行と集約 |
| `ConstraintAdjudicator` | `HardReportMsg`, `SoftReportMsg`, `ConsReportMsg` | `DecisionMsg`, `ConstraintReportMsg` | ACCEPT / REJECT / ADJUST の決定 |

## 3. Adjustment / Optimization フェーズ

| コンポーネント | 入力 | 出力 | 役割 |
| --- | --- | --- | --- |
| `AdjustmentRequestAgent` | `ConstraintReportMsg` | `AdjustSpecMsg` | 違反を調整要件へ変換 |
| `HardConstraintResolverAgent` | ハード違反、意図情報 | `HardResolverResult` | 実行不可時の代替案生成 |
| `SoftConstraintResolverAgent` | ソフト違反、意図情報 | `SoftResolverResult` | ソフト制約を緩和する調整案生成 |
| `ConsistencyConstraintResolverAgent` | 整合性違反、意図情報 | `ConsistencyResolverResult` | 矛盾の解消案生成 |
| `RecommendationAgent` | `AdjustSpecMsg` | `CandidatePlanMsg` 群 | 候補案の生成 |
| `RecursiveOptimizationAgent` | 候補案群、再評価器 | `OptimizationIterationMsg` 群 | 反復最適化 |
| `PlanSelector` | 候補案群、反復結果 | `FinalCommandMsg`, `RationaleMsg` | 最終採択 |

## 4. 共有基盤の入出力

| コンポーネント | 入力 | 出力 | 役割 |
| --- | --- | --- | --- |
| `Blackboard` | 各種 Message | 各種 Message / TraceLog | メッセージ共有、履歴、ログ管理 |
| `call_llm` | プロンプト、メッセージ列 | LLM 応答文字列 | OpenAI 呼び出しの共通層 |
| `evaluate_hard_constraints` | device, action, context, rules | 判定結果 dict | ハード制約の外部ツール実行 |
| `evaluate_soft_constraints` | device, action, context, rules | 判定結果 dict | ソフト制約の外部ツール実行 |

## 5. メインの流れ

1. ユーザー要求と環境情報を受け取る。
2. Understanding フェーズで TaskSpec を作る。
3. Constraint Reasoning フェーズで制約を評価する。
4. 必要なら Adjustment / Optimization フェーズへ進む。
5. 最終的に ACCEPT、REJECT、または ADJUST を返す。

## 6. 入力の代表例

- 自然言語のユーザー要求。
- `env` に入った温湿度、照度、在室、プライバシーモードなどの環境情報。
- `states` に入ったデバイスの現在状態。
- シナリオ固有のハードルールやソフトルール。

## 7. 出力の代表例

- 正規化済み要求。
- パース済みコマンド。
- 抽出された意図。
- ハード / ソフト / 整合性の制約レポート。
- 最終コマンドまたは拒否理由。
- 代替案や調整理由。
