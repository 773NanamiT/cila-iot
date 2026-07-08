# 比較実験（アブレーション）ガイド

Constraint-Aware LLM Agent では、制約タイプごとの評価方式を切り替えた **4 つの構成（A / B / C / D）** を
同一コード・同一データセット上で比較できます。論文の RQ1/RQ2（Table I, II）に対応します。

---

## 4 つの構成

| 構成 | 論文名 | ハード制約 | ソフト制約 | 整合性制約 |
|---|---|---|---|---|
| **A** | LLM-zero | LLM（zero-shot） | LLM（zero-shot） | LLM（direct / 1 ステップ） |
| **B** | LLM-zero/CoT | LLM（zero-shot） | LLM（zero-shot） | LLM（CoT / 多段） |
| **C** | Rule-zero | プログラムルール | プログラムルール | LLM（direct / 1 ステップ） |
| **D** | **Rule-CoT（提案手法）** | **プログラムルール** | **プログラムルール** | **LLM（CoT / 多段）** |

構成の切り替えは **専用の派生コードではなく、環境変数**で行います。比較ランナー
[`eval/scripts/run_abcd_comparative.py`](eval/scripts/run_abcd_comparative.py) が、構成ごとに
以下の環境変数を設定したうえで、同じ `src/` のパイプラインを実行します。

| 環境変数 | 役割 |
|---|---|
| `CILA_HARD_BACKEND` | ハード制約のバックエンド（`SRC`=プログラム / `LLM`） |
| `CILA_SOFT_BACKEND` | ソフト制約のバックエンド（`SRC` / `LLM`） |
| `CILA_*_AGENT_MODE` | ハード/ソフトの実行モード（`tool` / `zero_shot`） |
| `CILA_CONS_PROMPT_MODULE` | 整合性プロンプト（`evaluation.prompts.consistency.prompt_cot` または `...prompt_direct`） |

構成定義は `run_abcd_comparative.py` の `VARIANT_PROFILES` にあります。

---

## 実行方法

作業ディレクトリは `eval/scripts/` です。

```bash
cd eval/scripts

# 全構成（A, B, C, D）× 全 160 シナリオ
python run_abcd_comparative.py

# 構成を限定（例：C と D のみ）
python run_abcd_comparative.py --variants C D

# シナリオを限定
python run_abcd_comparative.py --range s001-s030
python run_abcd_comparative.py --scenarios s001 s084

# 補助オプション
python run_abcd_comparative.py --no-llm-judge      # LLM judge をスキップ
python run_abcd_comparative.py --visualize         # 図と HTML レポートを生成
python run_abcd_comparative.py --help              # 全オプション
```

各構成は内部で [`run_eval_with_detailed_logs.py`](eval/scripts/run_eval_with_detailed_logs.py)
を呼び出すため、出力は通常の eval ログ形式と同じです。

---

## 出力

既定の出力先は `eval/logs/comparative/<variant>/`（`--output-dir` で変更可）です。
構成ごとに以下が生成されます。

- `metrics.json` — Hard / Soft / Consistency の混同行列と Precision / Recall / F1、トークン使用量
- `run_summary.csv` — シナリオ別の判定・gold/pred ラベル・実行時間
- `scenario_scoreboard*.csv` — シナリオ別の 0–3 点スコア（生／ソート済み）
- `scenarios/*.json`, `stdout/`, `stderr/` — シナリオ別の詳細トレース

> 論文の表を構成する集計値（`metrics.json` ・ scoreboards）は、各構成の代表結果として
> [`paper_results/`](paper_results/) に同梱しています（詳細トレースは容量のため除外）。
> 出力物は実行で再生成されるため `.gitignore` 済みです。

---

## 評価指標

スコアの定義は [`eval/SCOREBOARD_COLUMN_GUIDE.md`](eval/SCOREBOARD_COLUMN_GUIDE.md) を参照してください。

- `hard_match` / `soft_match` / `cons_match`: gold と pred が一致なら 1
- `base_score_3` = 上記の合計（0–3）
- `metrics.json`: 制約タイプ別の Precision / Recall / F1

---

## 参考ファイル

| ファイル | 役割 |
|---|---|
| [`eval/scripts/run_abcd_comparative.py`](eval/scripts/run_abcd_comparative.py) | 比較実験ランナー（構成定義 `VARIANT_PROFILES`） |
| [`eval/scripts/run_eval_with_detailed_logs.py`](eval/scripts/run_eval_with_detailed_logs.py) | 単一構成の評価ランナー |
| [`src/cila/constraints/hard/detector.py`](src/cila/constraints/hard/detector.py) | ハード制約（`CILA_HARD_BACKEND` を解釈） |
| [`evaluation/cli/ablation/`](evaluation/cli/ablation/) | LLM バックエンドの client（A/B 構成で使用） |
| [`evaluation/prompts/consistency/`](evaluation/prompts/consistency/) | 整合性プロンプト（`prompt_cot` / `prompt_direct`） |
| [`CONSTRAINT_EVALUATION_METHOD.md`](CONSTRAINT_EVALUATION_METHOD.md) | 制約評価方式の詳細 |
