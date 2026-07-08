# 制約評価方式

Constraint-Aware LLM Agent は、3 種類の制約をそれぞれ適した方式で評価します（Phase 2: Constraint Reasoning）。

- **ハード制約 / ソフト制約**: プログラムによる決定的なルール評価
- **整合性制約**: LLM による Chain-of-Thought（多段）推論

---

## 1. ハード制約評価

**ファイル:** [src/cila/agent/constraint_reasoning/hard_constraint_agent.py](src/cila/agent/constraint_reasoning/hard_constraint_agent.py)

- **外部ツール（プログラム）**: `constraints.hard.tool.evaluate_hard_constraints`
- **実装形式**: LLM エージェントが tool を呼び出し、ツール内部の `evaluate_rule()` で決定的に判定
- **特徴**: 安全性・禁止事項・物理的/法的に不可能な操作を検出。デバイス情報・環境状態・ルール定義から判定。複数デバイス対応（`first_only` / `sequential` / `parallel`）

```python
from ...constraints.hard.tool import evaluate_hard_constraints

evaluation = evaluate_hard_constraints(want_dev, want_act, context, self.hard_rules)
violations = evaluation["violations"]
is_feasible = evaluation["is_feasible"]
```

> アブレーションで `CILA_HARD_BACKEND=LLM` を指定すると、プログラム評価の代わりに
> LLM ダイレクト判定（`evaluation/cli/ablation/`）に切り替わります（構成 A/B）。

---

## 2. ソフト制約評価

**ファイル:** [src/cila/agent/constraint_reasoning/soft_constraint_agent.py](src/cila/agent/constraint_reasoning/soft_constraint_agent.py)

- **外部ツール（プログラム）**: `constraints.soft.evaluator`
- **実装形式**: ルールベースのスコアリング
- **特徴**: 快適性・省エネ・ユーザ嗜好などの推奨制約を評価し、改善機会を提示。ハード制約と同様にプログラムベース

```python
from ...constraints.soft.evaluator import evaluate_soft_rule

if self.soft_rules:
    for rule in self.soft_rules:
        matched, rule_violations, rule_debug = evaluate_soft_rule(
            rule, want_dev, want_act, context
        )
        if matched:
            violations.append(violation_entry)
            improvement_opportunities.append(violation_entry)
```

> こちらも `CILA_SOFT_BACKEND=LLM` で LLM 評価に切り替え可能です（構成 A/B）。

---

## 3. 整合性制約評価

**ファイル:** [src/cila/agent/constraint_reasoning/cons_constraint_agent.py](src/cila/agent/constraint_reasoning/cons_constraint_agent.py)

- **LLM プロンプトベース**: `constraints.consistency.detector`
- **実装形式**: LLM による自然言語推論。プロンプトは `evaluation/prompts/consistency/` を動的 import
  （`prompt_cot`＝CoT 多段 / `prompt_direct`＝1 ステップ）
- **特徴**: デバイス間の矛盾・ユーザ意図の逸脱・環境を介した競合（C1/C2/C3）を検出

```python
from ...constraints.consistency.detector import detect_conflict_by_type

conflict_result = detect_conflict_by_type(
    user_command=user_command,
    env=env,
    states=states,
    flexible_rules=self.flexible_rules,
    prompt_module=self.prompt_module,   # CILA_CONS_PROMPT_MODULE で選択
)

if conflict_result.get("conflict"):
    inconsistencies.append({
        "type": conflict_result.get("type"),
        "description": conflict_result.get("step5_synthesis"),
    })
```

---

## 4. 制約評価の統合

**ファイル:** [src/cila/agent/constraint_reasoning/constraint_reasoning_agent.py](src/cila/agent/constraint_reasoning/constraint_reasoning_agent.py)

1. Phase 2 で 3 つのエージェント（Hard / Soft / Cons）を実行
2. 各レポートを集約し、[constraint_adjudicator.py](src/cila/agent/constraint_reasoning/constraint_adjudicator.py) が最終判定

```
ACCEPT  ← ハード ✓ かつ ソフト ✓ かつ 整合性 ✓
ADJUST  ← ハード ✓ かつ（ソフト ✗ または 整合性 警告）
REJECT  ← ハード ✗
```

---

## 5. 比較実験（アブレーション）

上記のとおり、ハード／ソフトのバックエンド（プログラム vs LLM）と整合性のプロンプト
（CoT vs direct）を環境変数で切り替えることで、論文の 4 構成（A/B/C/D）を同一コードで比較できます。
手順は [COMPARATIVE_EVALUATION_GUIDE.md](COMPARATIVE_EVALUATION_GUIDE.md) を参照してください。

---

## 参考ファイル

| ファイル | 役割 |
|---|---|
| `src/cila/agent/constraint_reasoning/hard_constraint_agent.py` | ハード制約エージェント |
| `src/cila/agent/constraint_reasoning/soft_constraint_agent.py` | ソフト制約エージェント |
| `src/cila/agent/constraint_reasoning/cons_constraint_agent.py` | 整合性制約エージェント（LLM） |
| `src/cila/agent/constraint_reasoning/constraint_reasoning_agent.py` | 統合エージェント |
| `src/cila/agent/constraint_reasoning/constraint_adjudicator.py` | 最終判定ロジック |
| `src/cila/constraints/hard/tool.py` | ハード制約評価（プログラム） |
| `src/cila/constraints/soft/evaluator.py` | ソフト制約評価（プログラム） |
| `src/cila/constraints/consistency/detector.py` | 整合性制約 LLM 検出器 |
| `evaluation/prompts/consistency/` | 整合性プロンプト（`prompt_cot` / `prompt_direct`） |
