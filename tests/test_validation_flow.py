"""
CommandParserAgent バリデーション機能のテスト
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from cila.agent.understanding.command_parser_agent import CommandParserAgent
from cila.agent.blackboard import Blackboard
import yaml

def load_devices_yaml():
    """devices.yamlを読み込む"""
    possible_paths = [
        os.path.join(os.path.dirname(__file__), 'devices.yaml'),
        os.path.join(os.path.dirname(__file__), 'examples', 'devices.yaml'),
    ]
    
    for path in possible_paths:
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
    
    # ファイルが見つからない場合はダミーデータを返す
    print("⚠️  devices.yaml が見つかりません。ダミーデータを使用します。")
    return {
        'devices': {
            'camera': {
                'name': 'Camera',
                'type': 'actuator',
                'actions': ['on', 'off', 'zoom_max', 'zoom_min']
            },
            'light': {
                'name': 'Light',
                'type': 'actuator',
                'actions': ['on', 'off', 'brightness_max', 'brightness_min']
            },
            'door': {
                'name': 'Door',
                'type': 'actuator',
                'actions': ['lock', 'unlock', 'open', 'close']
            }
        }
    }

def test_validation():
    """バリデーション機能をテスト"""
    
    # デバイス定義を読み込み
    devices_data = load_devices_yaml()
    
    # CommandParserAgentを初期化
    agent = CommandParserAgent(
        name="CommandParserAgent",
        use_llm=True,
        validation_strategy="hybrid"
    )
    
    # デバイス情報を設定
    agent.device_definitions = devices_data.get('devices', {})
    agent.device_actions_map = {
        device: info.get('actions', [])
        for device, info in agent.device_definitions.items()
    }
    
    print("=" * 80)
    print("CommandParserAgent バリデーション機能テスト")
    print("=" * 80)
    
    # テスト1: 有効なデバイス・アクション
    print("\n[テスト1] 有効なデバイス・アクション")
    valid_result = {
        "device_action_map": {"camera": ["on"]},
        "confidence": 0.9
    }
    is_valid, error_msg = agent._validate_parsed_result(valid_result)
    print(f"Result: {valid_result}")
    print(f"Valid: {is_valid}, Error: {error_msg}")
    assert is_valid, "Should be valid"
    
    # テスト2: 不正なデバイス
    print("\n[テスト2] 不正なデバイス")
    invalid_device_result = {
        "device_action_map": {"invalid_device": ["on"]},
        "confidence": 0.9
    }
    is_valid, error_msg = agent._validate_parsed_result(invalid_device_result)
    print(f"Result: {invalid_device_result}")
    print(f"Valid: {is_valid}, Error: {error_msg}")
    assert not is_valid, "Should be invalid"
    
    # テスト3: 不正なアクション
    print("\n[テスト3] 不正なアクション")
    invalid_action_result = {
        "device_action_map": {"camera": ["invalid_action"]},
        "confidence": 0.9
    }
    is_valid, error_msg = agent._validate_parsed_result(invalid_action_result)
    print(f"Result: {invalid_action_result}")
    print(f"Valid: {is_valid}, Error: {error_msg}")
    assert not is_valid, "Should be invalid"
    
    # テスト4: 複数アクション（すべて有効）
    print("\n[テスト4] 複数アクション（すべて有効）")
    multi_action_result = {
        "device_action_map": {"light": ["on", "brightness_max"]},
        "confidence": 0.9
    }
    is_valid, error_msg = agent._validate_parsed_result(multi_action_result)
    print(f"Result: {multi_action_result}")
    print(f"Valid: {is_valid}, Error: {error_msg}")
    assert is_valid, "Should be valid"
    
    # テスト5: 複数デバイス（混合）
    print("\n[テスト5] 複数デバイス（一部無効）")
    mixed_result = {
        "device_action_map": {
            "camera": ["on"],
            "invalid_device": ["do_something"],
            "light": ["brightness_max"]
        },
        "confidence": 0.9
    }
    is_valid, error_msg = agent._validate_parsed_result(mixed_result)
    print(f"Result: {mixed_result}")
    print(f"Valid: {is_valid}, Error: {error_msg}")
    assert not is_valid, "Should be invalid due to undefined device"
    
    print("\n" + "=" * 80)
    print("✅ すべてのバリデーションテストが成功しました")
    print("=" * 80)

if __name__ == "__main__":
    test_validation()
