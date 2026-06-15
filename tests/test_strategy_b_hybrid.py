#!/usr/bin/env python3
"""
戦略B（ハイブリッド検証ベース）のテスト。
複数デバイス・複数アクションシナリオの検証。
"""
import sys
import os
from pathlib import Path

# プロジェクトルートをPythonパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.cila.agent.understanding.command_parser_agent import CommandParserAgent


def test_multi_device_multi_action():
    """複数デバイス×複数アクション対応テスト"""
    print("\n=== 戦略B テスト: 複数デバイス×複数アクション ===\n")

    # CommandParserAgentの作成（戦略B）
    agent = CommandParserAgent(
        name="CommandParserAgent",
        use_llm=False,  # テスト用: LLM不使用（時間短縮）
        validation_strategy="hybrid",
    )

    # テストケース: 複数アクションを持つコマンド
    test_cases = [
        {
            "command": "カメラをオンにしてズームを最大にして",
            "expected_device": "camera",
            "expected_actions": ["on", "zoom_max"],
        },
        {
            "command": "ライトをつけて、明るさを最大にして",
            "expected_device": "light",
            "expected_actions": ["on", "brightness_max"],
        },
        {
            "command": "ドアをロックして窓を閉じて",
            "expected_devices": ["door_lock", "window"],
            "expected_actions": ["lock", "close"],
        },
        {
            "command": "エアコンをつけて温度を下げて",
            "expected_device": "air_conditioner",
            "expected_actions": ["on", "temperature_down"],
        },
        {
            "command": "ライトを消して照明を切ってください",
            "expected_device": "light",
            "expected_actions": ["off"],
        },
    ]

    # テスト実行
    for idx, test_case in enumerate(test_cases, 1):
        command = test_case["command"]
        print(f"[テスト {idx}] コマンド: {command}")

        # ルールベースのみで解析
        rule_result = agent._simple_parse_multi_action(command)
        print(f"  ルール解析結果: {rule_result}")

        # デバイス×アクションマップを表示
        device_action_map = rule_result.get("device_action_map", {})
        for device, actions in device_action_map.items():
            print(f"    - デバイス: {device}, アクション: {actions}")

        # コマンド生成
        commands = agent._build_commands(command, rule_result)
        print(f"  生成コマンド数: {len(commands)}")
        for cmd in commands:
            print(f"    - {cmd['device']}: {cmd['action']}")

        print()


def test_validation_merge():
    """検証・統合ロジックのテスト"""
    print("\n=== 戦略B テスト: 検証・統合ロジック ===\n")

    agent = CommandParserAgent(
        name="CommandParserAgent",
        use_llm=False,
        validation_strategy="hybrid",
    )

    # シミュレートされたLLM結果とルール結果
    llm_result = {
        "device_action_map": {"camera": ["on", "zoom_max"], "light": ["on"]},
        "devices": ["camera", "light"],
        "actions": ["on", "zoom_max"],
        "confidence": 0.85,
    }

    rule_result = {
        "device_action_map": {"camera": ["on", "zoom_max"]},
        "devices": ["camera"],
        "actions": ["on", "zoom_max"],
        "confidence": 0.7,
    }

    print("[テスト] LLMとルールベース結果の検証・統合")
    print(f"LLM結果: デバイス={llm_result['devices']}, アクション={llm_result['actions']}")
    print(f"ルール結果: デバイス={rule_result['devices']}, アクション={rule_result['actions']}")

    # 検証・統合
    merged, source = agent._validate_and_merge(llm_result, rule_result)
    print(f"\n統合結果（ソース: {source}）:")
    print(f"  デバイス×アクションマップ: {merged.get('device_action_map', {})}")
    print(f"  信頼度: {merged.get('confidence', 0)}")


def test_strategy_selection():
    """異なる戦略の選択テスト"""
    print("\n=== 戦略B テスト: 戦略選択 ===\n")

    strategies = ["hybrid", "llm_only", "rule_only"]

    for strategy in strategies:
        print(f"[戦略: {strategy}]")
        agent = CommandParserAgent(
            name="CommandParserAgent",
            use_llm=False,
            validation_strategy=strategy,
        )
        print(f"  検証戦略: {agent.validation_strategy}")
        print()


if __name__ == "__main__":
    test_multi_device_multi_action()
    test_validation_merge()
    test_strategy_selection()

    print("\n✅ すべてのテスト完了!")
