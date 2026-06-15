# general_prompt_builder.py

from ...utils.interface.formatter import format_dict_for_prompt

def build_general_prompt(
    user_command, user_intent, conflict_reason, env, states, critical_rules, flexible_rules
):

    return f"""
以下はスマート環境におけるユーザ命令と現在状況の衝突内容です。

【ユーザ命令】
{user_command}

【ユーザの意図】
{user_intent}

【衝突の内容】
{conflict_reason}

【ハード制約一覧】
{critical_rules}

【ソフト制約一覧】
{flexible_rules}

【現在の状況】
{format_dict_for_prompt("現在の環境", env)}
{format_dict_for_prompt("他の機器の状態", states)}

【タスク】
ユーザの意図を尊重しつつ、環境・デバイスとの調和を保つ「現実的で実用的な調整要求」を1つ、1〜2文で提案してください。

以下の手順に従ってください：
1. ユーザ命令の目的を推測する
2. 現状から実現可能な調整要求を考える（必ずハード制約に違反しない）
3. できれば設定値を調整して目的に近付ける提案をする
4. 実行しやすい具体的な言い換えを行う
5. ハード制約違反で代替不可能なら、その旨を丁寧に説明する

【重要な制約】
以下のモード操作は、ユーザ命令に明示的に記載された場合のみ提案してください：
- プライバシーモード
- 会議モード
- ラボモード
- 火災警報

これらのモード操作がユーザ命令に明示されていない場合は、提案に含めないでください。
代わりにデバイス操作（照明、エアコン、カメラなど）による調整要求を検討してください。

【出力形式】
提案: <ここに提案を記載>
""".strip()
