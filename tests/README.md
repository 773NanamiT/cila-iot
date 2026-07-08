# Constraint-Aware LLM Agent Tests

3フェーズパイプラインのテストスイート

## テスト構成

### ディレクトリ構成

- `tests/integration/` : パイプライン統合テスト
- `tests/scenario_checks/` : シナリオベース検証
- `tests/unit/tools/` : 制約ツール単体テスト
- `tests/unit/phase/` : フェーズ別ユニットテスト
- `tests/scenario/` : 共通シナリオfixture

### 単体テスト

#### tests/unit/phase/test_understanding_phase.py
Phase 1（Understanding）のテスト
- UserRequestAgent: 要求の正規化
- ContextCollectorAgent: 環境・機器状態の収集
- CommandParserAgent: コマンド解析
- IntentExtractorAgent: 意図抽出
- UnderstandingAggregator: 統合

#### tests/integration/test_constraint_reasoning_phase.py
Phase 2（Constraint Reasoning）のテスト
- HardConstraintAgent: ハード制約評価
- SoftConstraintAgent: ソフト制約評価
- ConsConstraintAgent: 整合性制約評価（LLM）
- ConstraintReasoningAgent: レポート集約
- ConstraintAdjudicator: 判定

#### tests/unit/phase/test_optimization_phase.py
Phase 3（Optimization）のテスト
- AdjustmentRequestAgent: 調整仕様生成（LLM）
- RecommendationAgent: 複数候補案生成（LLM）
- RecursiveOptimizationAgent: 反復最適化（LLM）
- PlanSelector: 最適案選択（LLM）

### 統合テスト

#### tests/integration/test_pipeline.py
パイプライン全体の統合テスト
- 基本的な実行フロー
- ACCEPT/REJECT/ADJUSTケース
- エラーハンドリング
- トレースログ

#### tests/scenario_checks/test_scenario_based.py
シナリオベースの統合テスト
- tests/scenario のシナリオファイルを使用
- ゴールドラベルとの比較
- 実際の使用ケースの検証

## シナリオファイル

`tests/scenario/` ディレクトリに以下のファイルが含まれます：

- **scenario.yaml**: テストシナリオの定義
- **user_request.yaml**: ユーザ要求
- **gold.yaml**: 期待される結果（ゴールドラベル）
- **devices.yaml**: デバイスカタログ
- **env.yaml**: 環境設定
- **states.yaml**: デバイス状態
- **critical_rules.yaml**: ハード制約ルール
- **flexible_rules.yaml**: ソフト制約ルール
- **consistency_rules.yaml**: 整合性制約ルール

## テストの実行

### すべてのテストを実行
```bash
cd .
pytest tests/ -v
```

### 特定のテストファイルを実行
```bash
pytest tests/test_simple_pipeline.py -v
pytest tests/unit/phase/test_understanding_phase.py -v
pytest tests/integration/test_constraint_reasoning_phase.py -v
pytest tests/unit/phase/test_optimization_phase.py -v
pytest tests/scenario_checks/test_scenario_based.py -v
```

### 特定のテストケースを実行
```bash
pytest tests/integration/test_pipeline.py::TestPipelineIntegration::test_pipeline_acceptance_case -v
```

### カバレッジ付きで実行
```bash
pytest tests/ --cov=src/cila --cov-report=html -v
```

## テスト戦略

### Phase 1: Understanding
- 各エージェントの独立性を検証
- 正規化、解析、意図抽出の精度を確認
- 統合フローの動作を検証

### Phase 2: Constraint Reasoning
- ハード制約、ソフト制約、整合性制約の評価精度を確認
- 判定ロジック（ACCEPT/REJECT/ADJUST）の妥当性を検証
- ゴールドラベルとの一致を確認

### Phase 3: Optimization
- LLMベースの提案生成の品質を確認
- 反復最適化の収束性を検証
- 最適案選択の妥当性を確認

### 統合テスト
- 3フェーズの連携動作を検証
- エンドツーエンドのフロー確認
- 実際の使用シナリオでの動作確認

## テストデータ

シナリオファイルは以下の基準で設計されています：

1. **S005**: ハード制約違反ケース（プライバシーモード中のマイク使用）
2. **火災警報ケース**: 安全性に関わるハード制約
3. **強風ケース**: 環境条件によるハード制約
4. **ソフト制約ケース**: 快適性・省エネに関する調整
5. **整合性ケース**: 矛盾するコマンドの検出

## 注意事項

- LLMを使用するテストは、API制限やコストに注意
- 環境変数 `OPENAI_API_KEY` の設定が必要
- シナリオファイルのパスが正しいことを確認
- テスト実行前に `pytest` と必要な依存パッケージをインストール

```bash
pip install pytest pytest-cov pyyaml
```

## トラブルシューティング

### インポートエラー
```bash
# プロジェクトルートから実行
cd .
pytest tests/
```

### シナリオファイルが見つからない
```bash
# tests/scenario/ の存在を確認
ls tests/scenario/
```

### LLM APIエラー
```bash
# APIキーの設定を確認
echo $OPENAI_API_KEY
```
