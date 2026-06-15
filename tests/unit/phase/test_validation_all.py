"""
バリデーション機能のテスト
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

# IntentExtractorのバリデーションをテスト
def test_intent_validation():
    from cila.agent.understanding.intent_extractor_agent import IntentExtractorAgent
    
    agent = IntentExtractorAgent()
    
    print("=" * 80)
    print("IntentExtractor バリデーションテスト")
    print("=" * 80)
    
    # テスト1: 有効なデータ
    print("\n[テスト1] 有効な意図データ")
    valid_data = {
        "primary_goal": "部屋を快適にする",
        "secondary_goals": ["省エネ"],
        "priorities": {
            "comfort": 0.8,
            "energy_efficiency": 0.6,
            "safety": 0.9,
            "convenience": 0.7,
            "privacy": 0.5
        },
        "constraints_from_intent": {}
    }
    is_valid, error = agent._validate_intent_result(valid_data)
    print(f"Valid: {is_valid}, Error: {error}")
    assert is_valid, "Should be valid"
    
    # テスト2: primary_goalが欠落
    print("\n[テスト2] primary_goalが欠落")
    invalid_data1 = {
        "secondary_goals": [],
        "priorities": {
            "comfort": 0.5,
            "energy_efficiency": 0.3,
            "safety": 0.8,
            "convenience": 0.6,
            "privacy": 0.7
        }
    }
    is_valid, error = agent._validate_intent_result(invalid_data1)
    print(f"Valid: {is_valid}, Error: {error}")
    assert not is_valid, "Should be invalid"
    
    # テスト3: 優先度が範囲外
    print("\n[テスト3] 優先度が範囲外")
    invalid_data2 = {
        "primary_goal": "test",
        "priorities": {
            "comfort": 1.5,  # 範囲外
            "energy_efficiency": 0.3,
            "safety": 0.8,
            "convenience": 0.6,
            "privacy": 0.7
        }
    }
    is_valid, error = agent._validate_intent_result(invalid_data2)
    print(f"Valid: {is_valid}, Error: {error}")
    assert not is_valid, "Should be invalid"
    
    print("\n✅ IntentExtractor バリデーション成功")


# ConsistencyConstraintのバリデーションをテスト
def test_consistency_validation():
    from cila.constraints.consistency.parser import _validate_consistency_result
    
    print("\n" + "=" * 80)
    print("ConsistencyConstraint バリデーションテスト")
    print("=" * 80)
    
    # テスト1: 有効なデータ
    print("\n[テスト1] 有効な整合性データ")
    valid_data = {
        "type": "C1",
        "conflict": True,
        "reasoning": "理由の説明",
        "chain_of_thought": {
            "step1_command_understanding": "コマンド理解",
            "step2_state_transitions": [],
            "step3_rule_checking": [],
            "step4_conflict_analysis": {},
            "step5_synthesis": "総合判断"
        }
    }
    is_valid, error = _validate_consistency_result(valid_data)
    print(f"Valid: {is_valid}, Error: {error}")
    assert is_valid, "Should be valid"
    
    # テスト2: 不正なtype
    print("\n[テスト2] 不正なtype")
    invalid_data1 = {
        "type": "C99",  # 不正
        "conflict": True,
        "reasoning": "test"
    }
    is_valid, error = _validate_consistency_result(invalid_data1)
    print(f"Valid: {is_valid}, Error: {error}")
    assert not is_valid, "Should be invalid"
    
    # テスト3: conflictがboolean以外
    print("\n[テスト3] conflictがboolean以外")
    invalid_data2 = {
        "type": "C1",
        "conflict": "yes",  # 文字列
        "reasoning": "test"
    }
    is_valid, error = _validate_consistency_result(invalid_data2)
    print(f"Valid: {is_valid}, Error: {error}")
    assert not is_valid, "Should be invalid"
    
    print("\n✅ ConsistencyConstraint バリデーション成功")


# Resolutionのバリデーションをテスト
def test_resolution_validation():
    from cila.resolution.general.general_response_parser import _validate_resolution_proposal
    
    print("\n" + "=" * 80)
    print("Resolution バリデーションテスト")
    print("=" * 80)
    
    # テスト1: 有効な提案
    print("\n[テスト1] 有効な提案データ")
    valid_proposal = {
        "proposal_id": 1,
        "title": "エネルギー効率重視案",
        "description": "省エネを重視",
        "commands": [
            {"device": "light", "action": "on", "value": 50}
        ],
        "rationale": "理由",
        "estimated_hard_satisfaction": True,
        "estimated_soft_score": 0.8
    }
    is_valid, error = _validate_resolution_proposal(valid_proposal)
    print(f"Valid: {is_valid}, Error: {error}")
    assert is_valid, "Should be valid"
    
    # テスト2: 必須フィールド欠落
    print("\n[テスト2] 必須フィールド欠落")
    invalid_proposal1 = {
        "proposal_id": 1,
        "title": "test"
        # description, commands, rationale が欠落
    }
    is_valid, error = _validate_resolution_proposal(invalid_proposal1)
    print(f"Valid: {is_valid}, Error: {error}")
    assert not is_valid, "Should be invalid"
    
    # テスト3: スコアが範囲外
    print("\n[テスト3] スコアが範囲外")
    invalid_proposal2 = {
        "proposal_id": 1,
        "title": "test",
        "description": "desc",
        "commands": [],
        "rationale": "reason",
        "estimated_soft_score": 1.5  # 範囲外
    }
    is_valid, error = _validate_resolution_proposal(invalid_proposal2)
    print(f"Valid: {is_valid}, Error: {error}")
    assert not is_valid, "Should be invalid"
    
    print("\n✅ Resolution バリデーション成功")


if __name__ == "__main__":
    test_intent_validation()
    test_consistency_validation()
    test_resolution_validation()
    
    print("\n" + "=" * 80)
    print("✅ 全てのバリデーションテストが成功しました")
    print("=" * 80)
