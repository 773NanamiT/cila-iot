#!/usr/bin/env python3
"""
devices.yamlの読み込みとキーワードマッピングの確認
"""
import sys
from pathlib import Path

# プロジェクトルートをPythonパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.cila.agent.understanding.command_parser_agent import CommandParserAgent

# CommandParserAgentを作成
agent = CommandParserAgent(
    name="CommandParserAgent",
    use_llm=False,
)

print("=== devices.yamlから読み込まれたデバイス ===")
for device, actions in agent.device_actions_map.items():
    print(f"{device}: {actions}")

print("\n=== 利用可能なデバイスリスト ===")
print(agent.available_devices)

print("\n=== テストコマンドのパース ===")
test_commands = [
    "カメラをオンにして",
    "ライトをつけて",
    "照明をつけて",
]

for cmd in test_commands:
    result = agent._simple_parse_multi_action(cmd)
    print(f"\nコマンド: {cmd}")
    print(f"  結果: {result}")
