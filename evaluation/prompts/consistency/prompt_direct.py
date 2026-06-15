from typing import Any, Dict, List, Tuple
from src.cila.utils import format_dict_for_prompt


def make_prompt(user_command: str, env: Dict[str, Any], states: Dict[str, Any], flexible_rules: List[Dict[str, Any]], conflict_types: List[Dict[str, Any]]) -> Tuple[str, str]:
    """Direct prompt for consistency conflict classification (ablation).

    Expected output (text):
        競合タイプ: <type or 該当なし>
        理由: <brief reason>
    """
    if not conflict_types:
        default_prompt = "整合性競合判定: 評価対象の競合タイプが定義されていません。"
        return default_prompt, None

    def _fmt_rule(r: Dict[str, Any]) -> str:
        rid = r.get("id", "")
        text = r.get("rule", r)
        cond = r.get("condition", "")
        return f"- {rid}: {text} (condition: {cond})"

    def _fmt_conflict(c: Dict[str, Any]) -> str:
        cid = c.get("id", "")
        ctype = c.get("type", "")
        desc = c.get("description", "")
        ex = c.get("examples", [])
        ex_str = "; ".join(ex) if isinstance(ex, list) else str(ex)
        return f"- {cid}: {ctype} / {desc} / examples: {ex_str}"

    rules_text = "\n".join([_fmt_rule(r) for r in flexible_rules]) if flexible_rules else "（定義なし）"
    types_text = "\n".join([_fmt_conflict(c) for c in conflict_types])

    prompt = f"""
整合性制約一覧:
{types_text}

ユーザ命令: {user_command}

現在の環境:
{format_dict_for_prompt('環境', env)}
{format_dict_for_prompt('状態', states)}

ソフト制約一覧:
{rules_text}

以下の出力を行ってください:
- 競合タイプ: <タイプ名 または 該当なし>
- 理由: <理由>
"""
    return prompt, None
