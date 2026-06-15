"""
全てのプロンプト関数が正しく動作するかテスト
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from cila.prompts import (
    build_intent_extraction_prompt,
    build_command_parser_prompt,
    build_consistency_constraint_prompt,
    build_consistency_constraint_system_prompt,
    build_general_resolution_prompt,
    build_resolution_system_prompt,
)

def test_prompt_functions():
    """全てのプロンプト生成関数をテスト"""
    
    print("=" * 80)
    print("プロンプト生成関数テスト")
    print("=" * 80)
    
    # 1. Intent Extraction Prompt
    print("\n[1] build_intent_extraction_prompt()")
    prompt1 = build_intent_extraction_prompt("部屋を明るくして")
    assert "部屋を明るくして" in prompt1
    assert "primary_goal" in prompt1
    print("✅ 成功")
    
    # 2. Command Parser Prompt
    print("\n[2] build_command_parser_prompt()")
    device_list = "- camera: on, off\n- light: on, off, brightness_max"
    prompt2 = build_command_parser_prompt("カメラをオンにして", device_list)
    assert "カメラをオンにして" in prompt2
    assert "camera" in prompt2
    print("✅ 成功")
    
    # 3. Consistency Constraint Prompt
    print("\n[3] build_consistency_constraint_prompt()")
    prompt3 = build_consistency_constraint_prompt(
        user_command="窓を開けてエアコンをつけて",
        env={"temperature": 25},
        states={"window": "closed"},
        flexible_rules=[],
        conflict_types={}
    )
    assert "窓を開けてエアコンをつけて" in prompt3
    print("✅ 成功")
    
    # 4. Consistency Constraint System Prompt
    print("\n[4] build_consistency_constraint_system_prompt()")
    prompt4 = build_consistency_constraint_system_prompt()
    assert "整合性" in prompt4 or "constraint" in prompt4.lower()
    print("✅ 成功")
    
    # 5. General Resolution Prompt
    print("\n[5] build_general_resolution_prompt()")
    prompt5 = build_general_resolution_prompt(
        user_command="部屋を涼しくして",
        user_intent="快適性重視",
        conflict_reason="エネルギー効率との競合",
        env={"temperature": 30},
        states={"ac": "off"}
    )
    assert "部屋を涼しくして" in prompt5
    assert "快適性重視" in prompt5
    print("✅ 成功")
    
    # 6. Resolution System Prompt
    print("\n[6] build_resolution_system_prompt()")
    prompt6 = build_resolution_system_prompt()
    assert len(prompt6) > 0
    assert "スマート" in prompt6 or "環境" in prompt6
    print("✅ 成功")
    
    print("\n" + "=" * 80)
    print("✅ 全てのプロンプト生成関数が正常に動作しました")
    print("=" * 80)

if __name__ == "__main__":
    test_prompt_functions()
