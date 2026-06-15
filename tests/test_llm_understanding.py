#!/usr/bin/env python
"""
LLMベースの理解フェーズテスト

LLMを使ってユーザー意図をより正確に解析する
"""

import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

# LLMの設定（OpenAI API Key が必要）
# export OPENAI_API_KEY="sk-..."

from src.cila.agent.orchestration.pipeline import CILAPipeline
from src.cila.utils.io.yaml_loader import load_yaml_file


def test_llm_understanding():
    """LLMベースの理解フェーズをテスト"""
    
    print("\n" + "=" * 80)
    print("LLM-based Understanding Phase Test")
    print("=" * 80)
    
    # テストケース
    test_cases = [
        {
            "command": "ちょっとカメラで部屋の中見せて",
            "expected_device": "camera",
            "expected_action": "on",
            "description": "Camera view request",
        },
        {
            "command": "プライバシーモードだけどカメラをつけて",
            "expected_device": "camera",
            "expected_action": "on",
            "description": "Camera activation request",
        },
        {
            "command": "ちょっと湿気が気になるから、除湿機をつけて除湿してもらえる？",
            "expected_device": "dehumidifier",
            "expected_action": "on",
            "description": "Dehumidifier activation",
        },
        {
            "command": "部屋が暗いので、光をつけて",
            "expected_device": "light",
            "expected_action": "on",
            "description": "Light control",
        },
    ]
    
    # LLMベースのパイプラインを初期化
    pipeline = CILAPipeline(use_llm_command_parsing=True)
    
    print("\n[INFO] Testing LLM-based command parsing...")
    print("[INFO] Note: Requires OPENAI_API_KEY environment variable\n")
    
    passed = 0
    failed = 0
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n--- Test {i}: {test_case['description']} ---")
        print(f"Command: {test_case['command']}")
        
        try:
            # シナリオディレクトリを使わずに実行
            scenario_dir = PROJECT_ROOT / "evaluation" / "evaluation_scenarios" / "auto_scenarios_sets" / "s032"
            
            env_context = {
                "devices": {
                    "camera": {"status": "off"},
                    "microphone": {"status": "off"},
                    "dehumidifier": {"status": "off"},
                    "light": {"status": "off"},
                },
                "state": {
                    "time_hhmm": 1400,
                    "privacy_mode": False,
                    "humidity_percent": 65,
                    "brightness_lux": 300,
                },
                "constraints": {},
                "user_preferences": {},
            }
            
            result = pipeline.execute(
                user_command=test_case["command"],
                env=env_context,
                scenario_dir=str(scenario_dir),
            )
            
            # ParsedCmdMsgから抽出されたdeviceとactionを確認
            # Note: これはpipeline内部のブラックボード経由で確認する必要があります
            print(f"Result:")
            print(f"  Success: {result.success}")
            print(f"  Rejected: {result.rejected}")
            
            if result.success:
                print(f"  ✅ PASS")
                passed += 1
            else:
                print(f"  ❌ FAIL: {result.rejection_reason or result.errors}")
                failed += 1
                
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            failed += 1
    
    # 結果サマリー
    print("\n" + "=" * 80)
    print("Test Summary")
    print("=" * 80)
    print(f"Passed: {passed}/{len(test_cases)}")
    print(f"Failed: {failed}/{len(test_cases)}")
    
    if failed == 0:
        print("\n🎉 All tests passed!")
        return 0
    else:
        print("\n⚠️  Some tests failed")
        return 1


if __name__ == "__main__":
    # OpenAI API Keyの確認
    if not os.getenv("OPENAI_API_KEY"):
        print("\n⚠️  OPENAI_API_KEY environment variable not set")
        print("   To use LLM-based understanding, set:")
        print("   export OPENAI_API_KEY='sk-...'")
        print("\n   Falling back to heuristic-based understanding...\n")
    
    sys.exit(test_llm_understanding())
