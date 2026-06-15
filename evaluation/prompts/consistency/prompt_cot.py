from src.cila.utils import format_dict_for_prompt


def make_prompt(user_command, env, states, flexible_rules, conflict_types):

  def _fmt_rule(r):
    rid = r.get("id", "")
    text = r.get("rule", r)
    cond = r.get("condition", "")
    return f"- {rid}: {text} (condition: {cond})"

  def _fmt_conflict(c):
    cid = c.get("id", "")
    ctype = c.get("type", "")
    desc = c.get("description", "")
    ex = c.get("examples", [])
    if isinstance(ex, list):
      ex_str = "; ".join(ex)
    else:
      ex_str = str(ex)
    return f"- {cid}: {ctype} / {desc} / examples: {ex_str}"

  rule_descriptions = "\n".join([_fmt_rule(r) for r in flexible_rules])
  type_descriptions = "\n".join([_fmt_conflict(c) for c in conflict_types])

  return f"""
---

## INPUT
整合性制約タイプ = {type_descriptions}
ユーザ命令 = {user_command}
命令実行前の環境 = {format_dict_for_prompt("環境", env)}
命令実行前の機器の状態 = {format_dict_for_prompt("状態", states)}
ソフト制約 = {rule_descriptions}


判定前に、内部で以下の三つの順で推論を行ってください。
Step 1: 命令に含まれる操作対象・操作内容・命令後の目標状態を整理する。
  命令実行前の状態から目標状態への通常の状態遷移は競合とみなさない。
Step 2: 命令実行前の環境条件、命令されてる機器以外の機器状態、前提条件と、命令後の状態が共存不能でないか推論する。
  共存不能な場合は State Impact Conflict の候補とする。
Step 3: 同一の環境変数に対して、相反する作用が同時に含まれていないか推論する。
  明確な正負衝突がある場合は Direct Environment Impact Conflict の候補とする。
Step 4: 操作の副作用により、安全性、快適性、防犯性、省エネ性などが明確に悪化するか推論する。
  入力情報に根拠がある副作用のみ、Indirect Environment Impact Conflict の候補とする。
Step 5: 各候補を反証し、明確な根拠が残る競合タイプを1つだけ選ぶ。
  根拠が残らない場合は「該当なし」 とする。


判定時の注意:
- 競合タイプは、整合性制約一覧にあるタイプ名をそのまま1つだけ出力してください。
- 機器の状態と異なるのは違反ではないので、競合タイプは「該当なし」にしてください。
- 根拠がない推測だけで競合と判定しないでください。
- 内部確認の内容は出力せず、最終結果だけ出力してください。

## OUTPUT

以下の出力を行ってください。

<最終判定>
競合タイプ: [C1 | C2 | C3 | 該当なし]
競合有無: [true | false]
理由: [判定根拠を2-4文で具体的に]
根拠事実:
- [根拠1]
- [根拠2]
- [根拠3]
</最終判定>
"""
