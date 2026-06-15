# combined_prompt_builder.py

from .combined_prompt_template import COMBINED_PROMPT_TEMPLATE

def build_combined_prompt(user_command, proposals, conflict, env, states):
    """
    複数制約群の提案を統合するためのプロンプトを構築する。
    """
    proposals_text = "\n".join(
        f"- [{p['source']}] 提案: {p['proposal']} 理由: {p['reason']}"
        for p in proposals
    )

    conflict_status = (
        "はい（何らかのルール違反や競合が存在します）"
        if conflict else
        "いいえ（全てのルールに適合しています）"
    )

    return COMBINED_PROMPT_TEMPLATE.format(
        user_command=user_command,
        proposals_text=proposals_text,
        env=env,
        states=states,
        conflict_status=conflict_status
    ).strip()
