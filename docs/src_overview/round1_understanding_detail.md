# Phase 1（Understanding）実装詳細

このドキュメントは、Round 1 の実装を「どのコンポーネントが、何を入力に、何を出力し、LLM をどう使っているか」という観点で整理した詳細版です。

## 1. 対象ファイル

- src/cila/agent/orchestration/pipeline.py（Round 1 セクション）
- src/cila/agent/understanding/user_request_agent.py
- src/cila/agent/understanding/command_parser_agent.py
- src/cila/agent/understanding/context_collector_agent.py
- src/cila/agent/understanding/intent_extractor_agent.py
- src/cila/agent/understanding/understanding_aggregator.py
- src/cila/prompts/command_parser.py
- src/cila/prompts/intent_extraction.py
- src/cila/utils/normalization/device_normalizer.py

## 2. Round 1 の全体フロー

```mermaid
flowchart TD
    UC[User Command] --> URA[UserRequestAgent]
    URA --> NRM[NormalizedReqMsg]

    UC --> CPA[CommandParserAgent]
    CPA --> PCM[ParsedCmdMsg]

    ENV[Environment] --> CCA[ContextCollectorAgent]
    CCA --> CTX[ContextMsg]

    NRM --> IEA[IntentExtractorAgent]
    PCM --> IEA
    IEA --> ITM[IntentMsg]

    NRM --> UA[UnderstandingAggregator]
    PCM --> UA
    CTX --> UA
    ITM --> UA

    UA --> TSK[TaskSpecMsg]
```

重要ポイント:

- Round 1 はすべてのエージェントが並列に実行（pipeline 側で逐次呼び出し）
- CommandParserAgent は LLM か rule-based かを動的に選択
- IntentExtractorAgent は常に LLM を使用
- UnderstandingAggregator は全メッセージの揃い具合を検証

## 3. UserRequestAgent の詳細

役割:

- ユーザーの生リクエストを正規化・曖昧解消

処理:

1. 入力: raw request text
2. 出力: NormalizedReqMsg
   - `normalized_text`: 正規化済みテキスト
   - `clarifications`: 曖昧解消メモ
   - `detected_prohibitions`: 禁止表現の検出

実装上の注意:

- 現在は簡易版（単純な strip と検出ロジック）
- 本来は LLM で詳細な正規化・曖昧解消を行うべき

## 4. CommandParserAgent の詳細

役割:

- ユーザーコマンドからデバイス・アクションペアを抽出

戦略:

- **Hybrid 検証ベース**
- LLM と rule-based の両方で解析し、バリデーションで検証

### 4.1 LLM 経路

流れ:

1. `_build_command_parse_prompt()` で devices.yaml を参照したプロンプト生成
2. `call_llm(...)` で gpt-4.1-nano を呼び出し
3. JSON 応答を抽出（```json``` ブロック処理）
4. `_validate_parsed_result()` で検証
5. 失敗時は `_parse_with_llm_with_correction()` で修正リトライ（最大 2 回）

返却形式:

```json
{
  "device_action_map": { "device": ["action1", "action2"] },
  "devices": ["device"],
  "actions": ["action1"],
  "confidence": 0.5,
  "primary_intent": "..."
}
```

### 4.2 Rule-Based 経路

実装: `_simple_parse_multi_action()`

- devices.yaml から動的にキーワードを構築
- 日本語・英語の別名マッピング対応
- 複数デバイス・複数アクション検出

### 4.3 結果の選択

優先度:

1. LLM が検証成功 → LLM 結果を採用
2. LLM が失敗 → rule-based 結果を採用

出力: ParsedCmdMsg

- `commands`: 構造化されたコマンド配列
- `command_format`: "dsl"
- `parsing_notes`: メタ情報（source, strategy, validation info など）

## 5. ContextCollectorAgent の詳細

役割:

- 環境情報（デバイス、権限、制約、環境状態）を収集

入力:

- `env`: 環境情報 dict
- `states`: デバイス状態 dict

処理:

1. `env` から device_list, environment_state, user_permissions, constraints を抽出
2. ネストなし環境にも対応（tests/scenario/env.yaml 形式）

出力: ContextMsg

- `device_list`: デバイスカタログ
- `environment_state`: 温度、湿度、在室状態など
- `device_states`: 各デバイスの状態
- `user_permissions`: ユーザー権限
- `constraints`: 追加制約

## 6. IntentExtractorAgent の詳細

役割:

- LLM を使ってユーザーの意図・目的を抽出

重要: **常に LLM を使用**（rule-based フォールバックなし）

### 6.1 LLM 呼び出し

流れ:

1. `build_intent_extraction_prompt()` でプロンプト生成
   - 要求から primary_goal, secondary_goals, priorities, constraints を抽出するプロンプト
2. `call_llm(...)` で gpt-4.1-nano を呼び出し
3. JSON 応答解析
4. `_validate_intent_result()` で検証
   - primary_goal が存在
   - priorities が 5 キー（comfort, energy_efficiency, safety, convenience, privacy）を持つ
   - 各スコアが [0.0, 1.0] 範囲

### 6.2 バリデーションエラー時

- デフォルト値を返す
  - primary_goal: "Fulfill user request"
  - priorities: すべて 0.5 で初期化（safety は 0.8）

出力: IntentMsg

- `primary_goal`: 主要目標
- `secondary_goals`: 副次目標
- `priorities`: 5 つのスコア dict
- `constraints_from_intent`: ユーザーが述べた制約

## 7. UnderstandingAggregator の詳細

役割:

- Round 1 の全結果を統合し、TaskSpecMsg を確定

処理:

1. Blackboard から 4 つのメッセージを読む
   - NormalizedReqMsg
   - ParsedCmdMsg
   - ContextMsg
   - IntentMsg
2. 整合性チェック: すべてが present か確認
3. TaskSpecMsg を生成

出力: TaskSpecMsg

- 上記 4 メッセージを集約
- `consistency_check`: 各メッセージの存在確認結果
- `readiness_to_evaluate`: すべてが揃っているか（Round 2 進行可否）

## 8. 入出力マップ（要約）

| エージェント | 入力 | 出力 |
| --- | --- | --- |
| UserRequestAgent | raw request text | NormalizedReqMsg |
| CommandParserAgent | request text, env | ParsedCmdMsg |
| ContextCollectorAgent | env, states | ContextMsg |
| IntentExtractorAgent | NormalizedReqMsg, ParsedCmdMsg (from Blackboard) | IntentMsg |
| UnderstandingAggregator | 全メッセージ (from Blackboard) | TaskSpecMsg |

## 9. LLM 呼び出し位置と特徴

### 9.1 CommandParserAgent の LLM

- 対象: `_parse_with_llm()`
- 関数: `call_llm()`
- プロンプト: devices.yaml 動的生成
- バリデーション: 解析結果を検証、失敗時はリトライ
- フォールバック: rule-based パース

### 9.2 IntentExtractorAgent の LLM

- 対象: `_extract_intent_with_llm()`
- 関数: `call_llm()`
- プロンプト: 固定（build_intent_extraction_prompt）
- バリデーション: JSON 構造と値域チェック
- フォールバック: デフォルト値（LLM 再呼び出しなし）

## 10. 複数デバイス・複数アクション対応

### 10.1 コマンドパーサー側

- device_action_map で複数デバイス・複数アクションを単一ユーザー要求から抽出
- 例: 「カメラをオンにしてズームを最大に」
  - `{ "camera": ["on", "zoom_max"] }`

### 10.2 pipeline での処理分岐

- pipeline.use_llm_command_parsing 設定で LLM 有効化可否を制御
- multi_device_mode（first_only/sequential/parallel）で複数デバイス処理を切り替え

## 11. 実装上の読み方（確認順）

1. UserRequestAgent（簡易版、拡張余地あり）
2. CommandParserAgent
   - LLM プロンプト生成（devices.yaml 参照）
   - バリデーション・リトライ
   - rule-based フォールバック
3. ContextCollectorAgent（フォーマット対応）
4. IntentExtractorAgent
   - LLM プロンプト（固定）
   - バリデーション（JSON スキーマ、値域）
   - デフォルト値フォールバック
5. UnderstandingAggregator
   - 整合性チェック
   - readiness_to_evaluate 決定

この順で読むと、Round 1 が「外部ツール化した Round 2/3 と異なり、LLM による動的解析を主体に設計されている」という意図が見えてきます。
