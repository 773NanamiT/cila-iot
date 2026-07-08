# `src/cila` 実装まとめ

このフォルダは、Constraint-Aware LLM Agent の実行本体である `src/cila` 配下の構造と役割を、機能ごとに整理した説明です。

## 全体像

`src/cila` は、ユーザー要求を受けて、理解・制約判定・調整・最終選択までを進めるマルチエージェント実装です。中心は Blackboard パターンで、各エージェントはメッセージを共有しながら段階的に処理します。

```mermaid
flowchart TD
    U[User Command] --> P1[Understanding Phase]
    P1 --> T[TaskSpecMsg]
    T --> P2[Constraint Reasoning]
    P2 --> H[HardReportMsg]
    P2 --> S[SoftReportMsg]
    P2 --> C[ConsReportMsg]
    H --> D[ConstraintAdjudicator]
    S --> D
    C --> D
    D -->|ACCEPT| F[Final Command]
    D -->|REJECT / ADJUST| A[AdjustmentRequestAgent]
    A --> R[Recommendation / Resolver]
    R --> P[PlanSelector]
    P --> F
```

## 各層の役割

### 1. `agent`
- 実行フローの中心です。
- `blackboard` が共有メッセージバス、`understanding` が要求理解、`constraint_reasoning` が制約評価、`optimization` が調整と最終選択を担当します。
- `orchestration/pipeline.py` が全体のオーケストレータです。

### 2. `constraints`
- 制約判定ロジックの本体です。
- `hard` は安全性や禁止事項のような強い制約を扱います。
- `soft` は快適性や好みのような緩い制約を扱います。
- `consistency` は要求や候補案の矛盾を LLM ベースで検査します。

### 3. `resolution`
- 制約違反が起きたときの再提案や統合評価を担当します。
- LLM による自然言語生成と、複数案の統合判断を担います。

### 4. `config`
- デバイス、状態、ルール、制約タイプ、最適化設定などを YAML と定数で管理します。
- パイプライン全体の振る舞いはこの設定に強く依存します。

### 5. `utils`
- LLM 呼び出し、正規化、比較、入出力、ログ、プロンプト補助などの共通機能です。
- ここは各エージェントから再利用される基盤層です。

### 6. `types`
- 静的型チェック用の TypedDict 定義です。
- 実行時の検証ではなく、IDE 補完と型安全性の補助が目的です。

## 実装上の特徴

- Blackboard を介するため、各エージェントは直接依存せず疎結合です。
- 理解フェーズで作った TaskSpec を制約評価に渡し、評価結果をもとに調整仕様を作ります。
- ハード制約はツール化されていて、LLM エージェントが外部ツールとして呼べる構成です。
- ソフト制約も同様にツール化されていて、LLM エージェントが外部ツールとして呼べる構成です。
- ソフト制約はルールベース、整合性制約は LLM ベースという役割分担になっています。
- ルールベースの判定本体は `constraints/hard/evaluator.py` と `constraints/soft/evaluator.py` にまとまっています。
- 最終的な ACCEPT / REJECT / ADJUST は制約報告を統合して決まります。

## 参照先

- 実行の入口: [src/cila/agent/orchestration/pipeline.py](../../src/cila/agent/orchestration/pipeline.py)
- メッセージ定義: [src/cila/agent/blackboard/messages.py](../../src/cila/agent/blackboard/messages.py)
- ハード制約: [src/cila/constraints/hard/tool.py](../../src/cila/constraints/hard/tool.py)
- ソフト制約: [src/cila/constraints/soft/tool.py](../../src/cila/constraints/soft/tool.py)
- 整合性制約: [src/cila/constraints/consistency/detector.py](../../src/cila/constraints/consistency/detector.py)
- LLM 共通処理: [src/cila/utils/llm_adapter.py](../../src/cila/utils/llm_adapter.py)
- 初学者向けの全体説明: [implementation_overview_beginner.md](./implementation_overview_beginner.md)
- 研究者・開発者向けの実装説明: [implementation_overview_researcher.md](./implementation_overview_researcher.md)
- 再実装仕様書（本文のみで再現可能な粒度）: [implementation_reproduction_spec.md](./implementation_reproduction_spec.md)
- Phase 1 要求理解 詳細: [round1_understanding_detail.md](./round1_understanding_detail.md)
- Hard/Soft tool calling 詳細: [constraint_tool_calling_detail.md](./constraint_tool_calling_detail.md)
- Phase 3 最適化 詳細: [phase3_optimization_detail.md](./phase3_optimization_detail.md)
