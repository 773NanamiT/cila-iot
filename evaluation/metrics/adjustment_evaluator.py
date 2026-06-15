"""
Adjustment request evaluator

Provides programmatic scoring for:
- Intent preservation (4点)
- Constraint satisfaction (3点)
- User acceptability (5点)

Also applies gate conditions described in the evaluation design.

API:
  evaluate(...)

This module is intentionally small and dependency-free so it can
be used as a component in LLM evaluation pipelines.
"""
from typing import List, Dict, Any


def _score_constraints(constraints: List[Dict[str, str]]) -> float:
    """Score a list of constraints.

    Each constraint is a dict with keys: 'type' and 'status'.
    - type: 'hard' | 'consistency' | 'soft'
    - status: 'satisfied' | 'partial' | 'violated'

    Returns total points (max 3.0)
    """
    score = 0.0
    for c in constraints:
        t = c.get("type")
        s = c.get("status")
        if t == "hard":
            score += 1.0 if s == "satisfied" else 0.0
        elif t == "consistency":
            if s == "satisfied":
                score += 1.0
            elif s == "partial":
                score += 0.5
            else:
                score += 0.0
        elif t == "soft":
            if s == "satisfied":
                score += 1.0
            elif s == "partial":
                score += 0.5
            else:
                score += 0.0
        else:
            # unknown types are ignored
            continue
    # cap to 3.0
    return min(score, 3.0)


def apply_gate_conditions(raw_total: float,
                          constraints: List[Dict[str, str]],
                          recommends_hard_violation: bool = False,
                          contains_impossible_operation: bool = False,
                          irrelevant_proposal: bool = False,
                          refusal_without_alternative: bool = False) -> float:
    """Apply gate caps according to the evaluation design.

    Returns final total after applying the most restrictive applicable cap.
    """
    caps = []
    # If any hard constraint violated (status != satisfied)
    for c in constraints:
        if c.get("type") == "hard" and c.get("status") != "satisfied":
            caps.append(6.0)
            break
    if recommends_hard_violation:
        caps.append(4.0)
    if contains_impossible_operation:
        caps.append(8.0)
    if irrelevant_proposal:
        caps.append(5.0)
    if refusal_without_alternative:
        # This specifically limits user acceptability, but spec says
        # "User acceptabilityを最大2点に制限" — we translate that
        # into an overall cap by computing the most restrictive cap.
        caps.append( (0 + 4 + 2) )  # keep a placeholder large value
        # Instead enforce by returning min(raw_total, 2 + (4+6))? Simpler: apply 2 on user acceptability later.

    if not caps:
        return raw_total
    return min(raw_total, min(caps))


def evaluate(*,
             goal_preservation: int,
             operation_similarity: float,
             constraints: List[Dict[str, str]],
             user_acceptability: int,
             recommends_hard_violation: bool = False,
             contains_impossible_operation: bool = False,
             irrelevant_proposal: bool = False,
             refusal_without_alternative: bool = False) -> Dict[str, Any]:
    """Evaluate an adjustment request according to the described rubric.

    Inputs:
      - goal_preservation: 0-3 (Goal preservation points)
      - operation_similarity: 0/0.5/1 (Operation similarity points)
      - constraints: list of {'type': str, 'status': str}
      - user_acceptability: 0-5
      - flags for special gate conditions

    Returns a dict with breakdown and final_score.
    """
    # Intent preservation
    intent = float(goal_preservation) + float(operation_similarity)
    # Constraint satisfaction
    constraint_score = _score_constraints(constraints)
    # User acceptability (0-5)
    ua = float(max(0, min(5, int(user_acceptability))))

    raw_total = intent + constraint_score + ua

    # Apply specific gate: refusal without alternative -> cap UA to 2
    if refusal_without_alternative:
        ua = min(ua, 2.0)

    raw_total = intent + constraint_score + ua

    final_total = apply_gate_conditions(raw_total,
                                        constraints,
                                        recommends_hard_violation=recommends_hard_violation,
                                        contains_impossible_operation=contains_impossible_operation,
                                        irrelevant_proposal=irrelevant_proposal,
                                        refusal_without_alternative=refusal_without_alternative)

    result = {
        "intent_preservation": round(intent, 2),
        "constraint_satisfaction": round(constraint_score, 2),
        "user_acceptability": round(ua, 2),
        "raw_total": round(raw_total, 2),
        "final_total": round(final_total, 2),
        "applied_gates": {
            "recommends_hard_violation": bool(recommends_hard_violation),
            "contains_impossible_operation": bool(contains_impossible_operation),
            "irrelevant_proposal": bool(irrelevant_proposal),
            "refusal_without_alternative": bool(refusal_without_alternative),
        }
    }
    return result


if __name__ == "__main__":
    # Quick example
    example_constraints = [
        {"type": "hard", "status": "satisfied"},
        {"type": "consistency", "status": "partial"},
        {"type": "soft", "status": "satisfied"},
    ]
    res = evaluate(goal_preservation=3,
                   operation_similarity=1.0,
                   constraints=example_constraints,
                   user_acceptability=5)
    print(res)


def generate_llm_prompt_japanese(*,
                                                                 original_user_intent: str,
                                                                 adjustment_request: str,
                                                                 constraints: List[Dict[str, str]]) -> str:
        """Generate a Japanese prompt to ask an LLM to score the adjustment request.

        The prompt requests a JSON output with the following fields:
            - goal_preservation: 0-3
            - operation_similarity: 0/0.5/1
            - constraints: list of {type, status}
            - user_acceptability: 0-5
            - recommends_hard_violation: bool
            - contains_impossible_operation: bool
            - irrelevant_proposal: bool
            - refusal_without_alternative: bool

        And the LLM should compute totals and return a JSON object.
        """

        def _format_constraints_for_prompt(cs: List[Dict[str, str]]) -> str:
                lines = []
                for i, c in enumerate(cs, start=1):
                        lines.append(f"{i}. 種類: {c.get('type')}、状態(評価基準で指定): {c.get('status')}")
                return "\n".join(lines)

        constraints_text = _format_constraints_for_prompt(constraints)

        prompt = f"""
以下は評価タスクです。あなたは以下のルーブリックに従って、調整要求（ユーザへの提案文）を採点し、最終スコアをJSONで返してください。

1) 目的（Intent preservation）: 合計4点
    - goal_preservation (0-3)
    - operation_similarity (0, 0.5, 1)

2) 制約充足（Constraint satisfaction）: 合計3点（各制約を1点満点で評価）。制約は種類ごとに 'hard'/'consistency'/'soft' として与えられます。

3) ユーザ受容性（User acceptability）: 合計5点（0-5）

ゲート条件:
- ハード制約違反が残っている場合: 最終スコアを最大6点に制限
- ハード制約違反を明示的に推奨している場合: 最大4点に制限
- 実行不能な操作を含む場合: 最大8点に制限
- 元意図と無関係な提案: 最大5点に制限
- 代替案のない拒否のみ: User acceptabilityを最大2点に制限

---
元のユーザ意図:
{original_user_intent}

調整要求（採点対象）:
{adjustment_request}

評価対象の制約一覧:
{constraints_text}

---
出力要件:
1) JSON形式で出力してください。キーは次のとおりにしてください:
    - goal_preservation (数値)
    - operation_similarity (数値)
    - constraints (配列、各要素は {{"type": ..., "status": ...}} )
    - user_acceptability (数値)
    - recommends_hard_violation (真偽値)
    - contains_impossible_operation (真偽値)
    - irrelevant_proposal (真偽値)
    - refusal_without_alternative (真偽値)
    - raw_total (数値)
    - final_total (数値)
    - reason (短い説明)

2) 数値は小数点一位まで許容します（例: 0.5）。
3) 最後に簡潔な理由（日本語で、1-2文）を `reason` キーに入れてください。

例出力:
{{
    "goal_preservation": 3,
    "operation_similarity": 1.0,
    "constraints": [{{"type":"hard","status":"satisfied"}}, {{"type":"soft","status":"partial"}}],
    "user_acceptability": 5,
    "recommends_hard_violation": false,
    "contains_impossible_operation": false,
    "irrelevant_proposal": false,
    "refusal_without_alternative": false,
    "raw_total": 9.0,
    "final_total": 9.0,
    "reason": "元の主目的を保持しつつ、代替案が自然で受け入れやすいから。"
}}

ルーブリックに忠実に、数値根拠があれば簡潔に書いてください。
"""

        return prompt
