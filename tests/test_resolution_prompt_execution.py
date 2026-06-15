"""
Resolution プロンプトの実際の実行結果を確認
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from cila.prompts.resolution_general import build_general_resolution_prompt, build_resolution_system_prompt

def test_resolution_prompt_execution():
    """
    Resolution プロンプトを生成して実際の形式を確認
    """
    print("=" * 80)
    print("Resolution プロンプト実行例")
    print("=" * 80)
    
    # テストシナリオ：窓を開けてエアコンをつける（矛盾）
    user_command = "窓を開けてエアコンをつけて"
    user_intent = "部屋を涼しくしたい"
    conflict_reason = "窓を開けるとエアコンの冷房効率が低下し、エネルギー効率が悪化します"
    env = {
        "temperature": 30,
        "humidity": 65,
        "time": "14:00",
        "season": "summer"
    }
    states = {
        "window": "closed",
        "ac": "off",
        "ac_temperature": 26
    }
    critical_rules = [
        {
            "rule_id": "CR1",
            "description": "エアコン動作中は窓を閉める"
        }
    ]
    flexible_rules = [
        {
            "rule_id": "FR1",
            "description": "エネルギー効率を考慮する",
            "weight": 0.7
        }
    ]
    
    # システムプロンプトを生成
    system_prompt = build_resolution_system_prompt()
    print("\n【システムプロンプト】")
    print(system_prompt)
    
    # メインプロンプトを生成
    main_prompt = build_general_resolution_prompt(
        user_command=user_command,
        user_intent=user_intent,
        conflict_reason=conflict_reason,
        env=env,
        states=states,
        critical_rules=critical_rules,
        flexible_rules=flexible_rules
    )
    
    print("\n【メインプロンプト】")
    print(main_prompt)
    
    print("\n" + "=" * 80)
    print("期待される応答形式")
    print("=" * 80)
    print("""
LLMは以下のような形式で3-5個の提案を返すことが期待されます：

[
  {
    "proposal_id": 1,
    "title": "エアコンのみ使用案",
    "description": "窓は開けず、エアコンだけで部屋を冷やす",
    "commands": [
      {"device": "window", "action": "close"},
      {"device": "ac", "action": "on"},
      {"device": "ac", "action": "set_temperature", "value": 24}
    ],
    "rationale": "エアコンの効率を最大化し、確実に部屋を冷やす",
    "estimated_hard_satisfaction": true,
    "estimated_soft_score": 0.8,
    "estimated_consistency_level": "consistent",
    "expected_effects": {
      "user_intent_alignment": "部屋が涼しくなるという目的は達成される",
      "constraint_compliance": "ハード制約を完全に満たす",
      "side_effects": "電力消費が増える"
    }
  },
  {
    "proposal_id": 2,
    "title": "自然換気優先案",
    "description": "窓を開けて自然換気のみで対応",
    "commands": [
      {"device": "window", "action": "open"},
      {"device": "ac", "action": "off"}
    ],
    "rationale": "エネルギー効率を最優先",
    "estimated_hard_satisfaction": true,
    "estimated_soft_score": 0.9,
    "estimated_consistency_level": "consistent",
    "expected_effects": {
      "user_intent_alignment": "冷房効果は限定的だが、エネルギー効率が高い",
      "constraint_compliance": "全ての制約を満たす",
      "side_effects": "外気温が高い場合、十分に冷えない可能性"
    }
  },
  {
    "proposal_id": 3,
    "title": "段階的冷房案",
    "description": "まずエアコンで冷やしてから窓を開ける",
    "commands": [
      {"device": "ac", "action": "on"},
      {"device": "ac", "action": "set_temperature", "value": 23},
      {"device": "window", "action": "close"}
    ],
    "rationale": "効率的に冷房した後、換気で快適性を維持",
    "estimated_hard_satisfaction": true,
    "estimated_soft_score": 0.85,
    "estimated_consistency_level": "partially_consistent",
    "expected_effects": {
      "user_intent_alignment": "段階的に目的を達成",
      "constraint_compliance": "初期段階で制約を満たす",
      "side_effects": "時間がかかる、2段階の操作が必要"
    }
  }
]
""")
    
    print("\n" + "=" * 80)
    print("バリデーション検証")
    print("=" * 80)
    
    # 模擬的な応答をバリデーション
    from cila.resolution.general.general_response_parser import _validate_resolution_proposal
    
    mock_proposal = {
        "proposal_id": 1,
        "title": "エアコンのみ使用案",
        "description": "窓は開けず、エアコンだけで部屋を冷やす",
        "commands": [
            {"device": "window", "action": "close"},
            {"device": "ac", "action": "on"}
        ],
        "rationale": "エアコンの効率を最大化",
        "estimated_hard_satisfaction": True,
        "estimated_soft_score": 0.8
    }
    
    is_valid, error = _validate_resolution_proposal(mock_proposal)
    print(f"\n模擬提案のバリデーション: Valid={is_valid}, Error={error}")
    
    if is_valid:
        print("✅ この形式の提案は正常に受け入れられます")
    
    print("\n" + "=" * 80)
    print("実行フロー")
    print("=" * 80)
    print("""
1. システムプロンプト + Few-shot例 + ユーザープロンプト → LLMに送信
2. LLMが3-5個の提案をJSON配列で返す
3. general_response_parser.py が応答をパース
4. 各提案に対して _validate_resolution_proposal() でバリデーション
5. 有効な提案のみを返却
6. RecommendationAgent または RecursiveOptimizationAgent が提案を使用
""")

if __name__ == "__main__":
    test_resolution_prompt_execution()
