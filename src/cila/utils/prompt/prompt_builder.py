# prompt_builder.py

def build_prompt_context(action_catalog, devices):
    """
    LLM 用の「参考情報つき」命令解析プロンプトを構築する。
    ※ 特定ファイル名をここに書かないこと（汎用処理の保持）
    """

    device_list = devices.get("actuators", [])
    action_list = action_catalog.get("actions", [])
    synonyms = action_catalog.get("synonyms", {})

    # If the devices mapping includes per-device actions (e.g., from a
    # scenario-local devices.yaml), include that detail in the prompt to help
    # the LLM map user commands to valid device-specific actions.
    per_device_actions = None
    if isinstance(devices, dict):
      # our generated devices.yaml uses top-level keys for devices mapped to
      # dicts containing an "actions" list. Detect that shape.
      sample_keys = list(devices.keys())
      if sample_keys and isinstance(devices.get(sample_keys[0]), dict):
        per_device_actions = {k: v.get("actions") for k, v in devices.items() if isinstance(v, dict)}

    extras = ""
    if per_device_actions:
      extras_lines = ["\nデバイスごとの利用可能アクション:"]
      for dev, acts in per_device_actions.items():
        extras_lines.append(f"- {dev}: {acts}")
      extras = "\n" + "\n".join(extras_lines)

    context = f"""
あなたはスマートホームの指示解析アシスタントです。
ユーザが自然言語で入力した命令を、
以下の JSON 構造に変換してください：

{{
  "device": "...",
  "action": "...",
  "value": {{ ... }}
}}

## 注意
- 以下の情報は「参考情報」です。ルールではありません。
- LLM はこれを踏まえて柔軟に推論してください。

参考デバイス候補: {device_list}
参考アクション候補: {action_list}
{extras}
同義語一覧:
  - device: {synonyms.get("device", [])}
  - action: {synonyms.get("action", [])}

出力は必ず JSON のみ。
"""
    return context.strip()
