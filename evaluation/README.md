# evaluation/

`evaluation/` は、評価データセット・アブレーション用プロンプト・LLM バックエンド、および
結果集約の補助ライブラリをまとめた領域です。論文実験の中核（`eval/` の比較ランナー）から
参照されます。

## 主要な構成（実験で使用）

| パス | 役割 |
|---|---|
| `evaluation/evaluation_scenarios/auto_scenarios_sets/` | **160 シナリオの評価データセット**（実験の正データ） |
| `evaluation/prompts/consistency/` | 整合性プロンプト。`prompt_cot.py`（CoT, 構成 D/B）と `prompt_direct.py`（direct, 構成 C/A） |
| `evaluation/prompts/hard/`, `evaluation/prompts/soft/` | ハード／ソフトの LLM 用プロンプト |
| `evaluation/cli/ablation/` | LLM バックエンドの client。`src/` から動的 import され、構成 A/B（ハード・ソフトを LLM で評価）を実現 |

これらは比較ランナー [`eval/scripts/run_abcd_comparative.py`](../eval/scripts/run_abcd_comparative.py)
が環境変数（`CILA_CONS_PROMPT_MODULE` など）経由で選択します。詳細は
[`COMPARATIVE_EVALUATION_GUIDE.md`](../COMPARATIVE_EVALUATION_GUIDE.md) を参照してください。

## 補助ライブラリ（結果の集約・分析）

| パス | 役割 |
|---|---|
| `analysis/` | 集約・分類・フィルタ・レポート |
| `metrics/` | 指標計算 |
| `exporters/` | CSV / Excel などへの出力 |
| `dataset_ops/`, `datasets/` | データセットの整形・分割・管理 |
| `core/`, `utils/`, `tools/` | 中核ロジック・共通ユーティリティ・補助ツール |
| `cli/` | 評価系 CLI（`cli/ablation/` 以外は分析・整形用） |

## 参照

- 全体の構成方針: [`docs/PROJECT_STRUCTURE.md`](../docs/PROJECT_STRUCTURE.md)
- 評価の実行手順: [`eval/README.md`](../eval/README.md)
- 比較実験（アブレーション）: [`COMPARATIVE_EVALUATION_GUIDE.md`](../COMPARATIVE_EVALUATION_GUIDE.md)
