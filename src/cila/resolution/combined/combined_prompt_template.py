# combined_prompt_template.py

COMBINED_PROMPT_TEMPLATE = """
ユーザ命令:{user_command}

各モジュールの提案:
{proposals_text}

環境情報:
{env}

デバイス状態:
{states}

違反・競合状態:
{conflict_status}

---

まず、ユーザ命令に対する「可否」を理由付きで述べてください。

次に、複数の提案（critical / flexible / conflict）を総合的に判断し、
安全性・快適性・効率性のバランスを取った最終操作提案を「一文で」提示してください。

【出力形式】
- 提案: 〈最終提案〉
- ユーザ命令: 〈元のユーザ命令〉
- 可否(理由): 〈可否と簡潔な理由〉
- 最終提案目的: 〈提案の目的を一語で〉
"""
