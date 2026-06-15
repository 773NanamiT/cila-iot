#!/usr/bin/env python
"""
複数シナリオでの実行テスト
制約ルールが正しく動作することを確認
"""

import sys
from pathlib import Path
import json

# パスの設定
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.cila.agent.orchestration.pipeline import CILAPipeline
from src.cila.utils.io.yaml_loader import load_yaml_file

def test_scenario(scenario_id: str, expected_rejection: bool = False):
    """
    指定されたシナリオでパイプラインを実行してテスト
    
    Args:
        scenario_id: シナリオID (例: "s003")
        expected_rejection: 制約違反でREJECT期待の場合True
    """
    print("\n" + "=" * 80)
    print(f"Test Scenario: {scenario_id}")
    print("=" * 80)
    
    scenario_dir = PROJECT_ROOT / "evaluation" / "evaluation_scenarios" / "auto_scenarios_sets" / scenario_id
    
    if not scenario_dir.exists():
        print(f"❌ Scenario directory not found: {scenario_dir}")
        return False
    
    # YAMLファイルを読み込み
    try:
        scenario_yaml = load_yaml_file(scenario_dir / "scenario.yaml")
        user_request = load_yaml_file(scenario_dir / "user_request.yaml")
        env_yaml = load_yaml_file(scenario_dir / "env.yaml")
        states_yaml = load_yaml_file(scenario_dir / "states.yaml")
        devices_yaml = load_yaml_file(scenario_dir / "devices.yaml")
        
        print(f"\n[INFO] Scenario: {scenario_yaml.get('Name', 'N/A')}")
        print(f"       Description: {scenario_yaml.get('Description', 'N/A')}")
        
        # UserCommandsから最初のコマンドを取得
        user_commands = user_request.get('UserCommands', [])
        user_command = user_commands[0] if user_commands else None
        
        if not user_command:
            print(f"❌ No user command found in scenario")
            return False
            
        print(f"       User Command: {user_command}")
        
        # 環境コンテキストを構築
        env_context = {
            "devices": devices_yaml,
            "state": env_yaml,  # states_yamlではなくenv_yamlを使う（環境変数を含む）
            "constraints": {},
            "user_preferences": {},
        }
        
        # パイプライン実行
        pipeline = CILAPipeline()
        
        print("\n[1] Executing pipeline...")
        result = pipeline.execute(
            user_command=user_command,
            env=env_context,
            scenario_dir=str(scenario_dir)
        )
        
        # 詳細サマリーを表示
        print("\n" + result.display_execution_summary(verbose=True))
        
        # 期待値チェック
        print("\n[Validation]:")
        if expected_rejection:
            if result.rejected:
                print("    ✅ PASS: Expected rejection occurred")
                return True
            else:
                print("    ❌ FAIL: Expected rejection but was accepted")
                return False
        else:
            if not result.rejected:
                print("    ✅ PASS: Expected acceptance occurred")
                return True
            else:
                print("    ❌ FAIL: Expected acceptance but was rejected")
                return False
        
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """メインテスト実行"""
    print("\n" + "=" * 80)
    print("CILA Pipeline - Multiple Scenario Execution Test")
    print("=" * 80)
    
    test_cases = [
        # (scenario_id, expected_rejection)
        ("s001", True),   # プライバシーモード違反 - Reject期待（H1: カメラ禁止）
        ("s003", True),   # プライバシーモード違反 - Reject期待（H1: カメラ禁止）
        ("s032", False),  # ソフト制約のみ - Accept期待
    ]
    
    results = []
    for scenario_id, expected_rejection in test_cases:
        result = test_scenario(scenario_id, expected_rejection)
        results.append((scenario_id, result))
    
    # 最終結果サマリー
    print("\n" + "=" * 80)
    print("Test Summary")
    print("=" * 80)
    
    for scenario_id, passed in results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"  {status}: {scenario_id}")
    
    total = len(results)
    passed = sum(1 for _, p in results if p)
    
    print(f"\nTotal: {passed}/{total} scenarios passed")
    
    if passed == total:
        print("\n🎉 All tests passed!")
        return 0
    else:
        print("\n⚠️  Some tests failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
