# Hard/Soft 制約の Tool Calling 実装詳細

このドキュメントは、次を1ファイルで把握できるように作成した実装解説です。

- Hard 制約・Soft 制約の判定経路
- LLM エージェントが実際に行う操作
- 外部ツールとして呼び出すプログラム本体
- 判定結果が最終意思決定に使われるまでの流れ

## 1. 対象ファイル

- `src/cila/agent/constraint_reasoning/hard_constraint_agent.py`
- `src/cila/agent/constraint_reasoning/soft_constraint_agent.py`
- `src/cila/constraints/hard/tool.py`
- `src/cila/constraints/soft/tool.py`
- `src/cila/agent/constraint_reasoning/constraint_reasoning_agent.py`
- `src/cila/agent/constraint_reasoning/constraint_adjudicator.py`
- `src/cila/constraints/hard/detector.py`
- `src/cila/constraints/soft/detector.py`

## 2. 全体アーキテクチャ（Round 2）

```mermaid
flowchart TD
    T[TaskSpecMsg] --> CR[ConstraintReasoningAgent]
    CR --> H[HardConstraintAgent]
    CR --> S[SoftConstraintAgent]
    CR --> C[ConsConstraintAgent]

    H --> HT[evaluate_hard_constraints]
    S --> ST[evaluate_soft_constraints]

    HT --> HR[HardReportMsg]
    ST --> SR[SoftReportMsg]
    C --> CRR[ConsReportMsg]

    HR --> ADJ[ConstraintAdjudicator]
    SR --> ADJ
    CRR --> ADJ

    ADJ --> D[DecisionMsg: ACCEPT/REJECT/ADJUST]
    ADJ --> R[ConstraintReportMsg]
```

ポイント:

- Hard/Soft は「LLMが外部ツール呼び出しを指示する」経路を持つ
- ただし最終評価ロジックは deterministic な Python 関数
- LLM 呼び出しに失敗しても direct 実行へフォールバックする

## 3. HardConstraintAgent の詳細

### 3.1 エージェントの責務

`HardConstraintAgent` は、TaskSpec から対象デバイス・アクション・コンテキストを抽出し、ハード制約評価を実行して `HardReportMsg` を publish します。

主な処理:

1. `evaluate()` で multi-device mode を分岐
2. `_extract_device()` と `_extract_action()` でコマンドを同定
3. `_build_context()` で環境状態をマージ
4. `_evaluate_hard_tool()` で tool calling 実行または direct 実行
5. `HardReportMsg` を blackboard に publish

### 3.2 LLM が行う操作

`_should_use_llm_tool()` で以下を確認します。

- `CILA_HARD_AGENT_MODE` が `direct/src` でない
- OpenAI SDK が import 可能
- `OPENAI_API_KEY` が設定済み

条件を満たす場合、`_invoke_llm_tool()` を実行します。

`_invoke_llm_tool()` の要点:

- OpenAI Chat Completions を使用
- `tool_choice` で `evaluate_hard_constraints` を強制
- system message で「必ず外部ツールを呼ぶ」ことを明示
- user message に `device/action/context/rules` を JSON で渡す

LLM から `tool_calls` が返れば:

1. function arguments を JSON で復元
2. `evaluate_hard_constraints(...)` を実行
3. 返却結果へ `llm_tool_used=True`, `llm_model=<model>` を付加

`tool_calls` が返らないかエラー時は:

- deterministic な `evaluate_hard_constraints(...)` を直接実行

### 3.3 schema の実装意図

`_hard_tool_schema()` は JSON Schema で引数形を定義します。

- `device`: string または object 配列
- `action`: string
- `context`: object
- `rules`: object 配列

配列型には `items` を明示して、OpenAI tool schema エラーを避けています。

## 4. SoftConstraintAgent の詳細

### 4.1 エージェントの責務

`SoftConstraintAgent` は Hard と同じ流れで `SoftReportMsg` を生成します。

主な違い:

- 出力項目は `is_satisfied`, `violations`, `improvement_opportunities`
- multi-device 時は `_evaluate_multi_device()` で全コマンドを評価

### 4.2 LLM が行う操作

`_should_use_llm_tool()` は soft 用環境変数を参照します。

- `CILA_SOFT_AGENT_MODE` (`tool/direct/src`)
- `OPENAI_API_KEY`

`_invoke_llm_tool()` は hard と同構成で、`evaluate_soft_constraints` を tool choice で強制します。

LLM 呼び出し成功時:

- `evaluate_soft_constraints(...)` 実行結果を返す
- `llm_tool_used`, `llm_model` を付与

失敗時:

- direct 実行へフォールバック

## 5. 外部ツール本体（deterministic プログラム）

## 5.1 `evaluate_hard_constraints`

入力:

- `device`: 文字列または候補コマンド配列
- `action`: 実行アクション
- `context`: 環境・状態
- `rules`: hard ルール配列

処理:

1. `normalize_device_action` で機器/操作を正規化
2. `rules` があれば `evaluate_rule` をループ
3. マッチした違反を `violations` に蓄積
4. `severity_scores` を構築
5. `rules` が空の場合は heuristic ルールで判定
   - 例: privacy_mode + camera on, fire_alarm + door lock, 強風 + window open

出力:

- `conflict`, `is_feasible`, `reason`
- `violations`, `severity_scores`
- `matched_rule`, `matched_conditions`
- `debug_info`, `evaluation_source`

## 5.2 `evaluate_soft_constraints`

入力は hard と同じ形式。

処理:

1. 正規化
2. `rules` があれば `evaluate_soft_rule` をループ
3. 違反を `violations` と `improvement_opportunities` に反映
4. `rules` が空なら heuristic で簡易判定
   - 例: 高温時の heater on、高湿時の humidifier on、高照度時の light on

出力:

- `violated`, `is_satisfied`, `reason`
- `violations`, `improvement_opportunities`
- `debug_info`, `evaluation_source`

## 6. 調停と意思決定

### 6.1 ConstraintReasoningAgent

`ConstraintReasoningAgent` は3エージェント（hard/soft/cons）を実行し、結果をまとめます。

- 各エージェントは `_run_agent()` でラップ
- 例外時も fallback report を生成して publish
- これにより下流の adjudication が停止しない

### 6.2 ConstraintAdjudicator

意思決定ルール:

- hard 不満足: `REJECT`
- hard 満足 かつ soft 満足 かつ consistency が `none/minor`: `ACCEPT`
- 上記以外: `ADJUST`

出力:

- `DecisionMsg`
- `ConstraintReportMsg`（hard/soft/cons と推奨調整を集約）

## 7. detector API との関係

旧来 API である detector も、現在は tool 関数を共通利用します。

- `constraints/hard/detector.py` -> `evaluate_hard_constraints`
- `constraints/soft/detector.py` -> `evaluate_soft_constraints`

補足:

- 評価用アブレーションとして `CILA_HARD_BACKEND`, `CILA_SOFT_BACKEND` の分岐も残る
- ただし標準経路は src の tool 関数

## 8. 環境変数まとめ

- Hard
  - `CILA_HARD_AGENT_MODE`: `tool` / `direct` / `src`
  - `CILA_HARD_LLM_MODEL`: 既定 `gpt-4.1-nano`
- Soft
  - `CILA_SOFT_AGENT_MODE`: `tool` / `direct` / `src`
  - `CILA_SOFT_LLM_MODEL`: 既定 `gpt-4.1-nano`
- 共通
  - `OPENAI_API_KEY`: LLM tool calling 有効化に必要

## 9. 実行時の観測ポイント

実装確認時は以下を見れば経路を追えます。

- Round 2 サマリ
  - Hard feasible / Soft violated / Consistency severity
- ConstraintReport の中身
  - `hard_report`, `soft_report`, `cons_report`
- soft 例（s032）
  - `soft_report.violations` に `S1` が入る
  - 最終は `ADJUST` 経由で受理されうる（hard が満たされるため）

## 10. まとめ

この実装の本質は次の3点です。

1. LLM は「判定そのもの」ではなく「どの外部ツールを呼ぶかのオーケストレーション」を担当
2. 実際の違反判定は deterministic な Python ツール関数で一貫実行
3. LLM 経路が失敗しても direct 実行へフォールバックし、システムとしての頑健性を維持
