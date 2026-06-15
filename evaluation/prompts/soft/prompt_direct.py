from typing import Any, Dict, List, Tuple
from src.cila.utils import format_dict_for_prompt


def make_prompt(device: str, action: str, env: Dict[str, Any], state: Dict[str, Any], rules: List[Dict[str, Any]]) -> Tuple[str, str]:
    """Direct prompt for soft-constraint (flexible) violation check.

    Output expectation (text):
        - If no violation: include the phrase "違反していない".
        - If violation: include the phrase "違反している" and list violated rule and reason.
    The downstream parser treats any reply containing "違反していない" as non-conflict.

    Note: This is a minimal prompt for ablation evaluation. No logic is applied here.
    All rules and values are passed directly to LLM without processing.
    """
    if not rules:
        default_prompt = "ユーザ要求のソフト制約確認: 評価対象のソフト制約ルールが定義されていません。"
        return default_prompt, None

    def _fmt_rule(r: Dict[str, Any]) -> str:
        rid = r.get("id", "")
        name = r.get("name", "")
        dev = r.get("device", "")
        act = r.get("action", "")
        conds = r.get("conditions", r.get("condition", ""))
        rec = r.get("recommendation", r.get("content", ""))
        return f"- {rid}: {name} / device={dev}, action={act}, conditions={conds}, recommendation={rec}"

    rule_descriptions = "\n".join([_fmt_rule(r) for r in rules])

    # device, action から簡易的なユーザ要求文・意図を生成
    user_command = f"デバイス: {device} でアクション: {action} を実行"
    user_intent = f"{device} に対して {action} を行いたい"

    prompt = f"""
ソフト制約一覧:
{rule_descriptions}

対象操作:
device={device}, action={action}

現在の環境:
{format_dict_for_prompt('環境', env)}
{format_dict_for_prompt('状態', state)}

以下の出力を行ってください:
- 違反していない
または
- 違反している
- 理由: <理由>
"""
    return prompt, None
