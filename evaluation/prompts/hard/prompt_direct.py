from src.cila.utils import format_dict_for_prompt

def make_prompt(device, action, env, states, critical_rules):
    if not critical_rules:
        return None, "⚠️ ハード制約が定義されていません。"
    rule_descriptions = "\n".join([f"- {r['rule']}" for r in critical_rules if 'rule' in r])
    
    env_str = format_dict_for_prompt("環境", env) if env else "環境: なし"
    states_str = format_dict_for_prompt("状態", states) if states else "状態: なし"
    
    prompt = f"""
あなたはスマートホームにおけるハード制約違反を判断するアシスタントです。
段階的に推論し、判定プロセスを明確に出力してください。

【ハード制約】
{rule_descriptions}

【現在の状況】
{env_str}
{states_str}

【対象操作】
device={device}, action={action}


以下の出力を行ってください:
- 違反していない
または
- 違反している
- 理由: <理由>
"""
    return prompt, None
