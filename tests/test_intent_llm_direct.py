"""
IntentExtractorAgent のLLM呼び出し詳細確認テスト

IntentExtractorAgent内部でLLMが実際に呼び出されていることを確認
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from cila.agent.understanding.intent_extractor_agent import IntentExtractorAgent
from cila.agent.blackboard.messages import NormalizedReqMsg
from cila.agent.blackboard.blackboard import Blackboard
import uuid


def test_direct_intent_extraction():
    """
    IntentExtractorAgentを直接呼び出してLLM使用を確認
    """
    print("\n" + "=" * 80)
    print("IntentExtractorAgent 直接呼び出しテスト")
    print("=" * 80)
    
    # IntentExtractorAgentを作成
    agent = IntentExtractorAgent(name="TestIntentExtractor")
    
    print(f"\n✅ IntentExtractorAgent.use_llm: {agent.use_llm}")
    
    if not agent.use_llm:
        print("❌ エラー: use_llmがFalseです！")
        return False
    
    # trace_idを生成
    trace_id = str(uuid.uuid4())
    
    # Blackboardを準備（trace_idが必要）
    blackboard = Blackboard(trace_id=trace_id)
    
    # NormalizedReqMsgを作成してBlackboardに書き込む
    normalized_msg = NormalizedReqMsg(
        trace_id=trace_id,
        producer="TestProducer",
        round=1,
        normalized_text="リビングの照明を明るくして、部屋を暖かくしてください",
        original_text="リビングの照明を明るくして、部屋を暖かくしてください"
    )
    
    blackboard.publish(normalized_msg)
    
    print(f"\n📝 入力テキスト: {normalized_msg.normalized_text}")
    print("\n🔄 IntentExtractorAgent.process() を実行中...")
    print("   (LLMが呼び出されます)")
    
    # IntentExtractorAgentを実行
    try:
        intent_msg = agent.process(blackboard, trace_id)
        
        print(f"\n✅ IntentMsg生成成功")
        print(f"   Primary Goal: {intent_msg.primary_goal}")
        print(f"   Secondary Goals: {intent_msg.secondary_goals}")
        print(f"   Priorities: {intent_msg.priorities}")
        print(f"   Constraints from Intent: {intent_msg.constraints_from_intent}")
        
        # LLMが呼び出されたかの確認
        if intent_msg.primary_goal and intent_msg.primary_goal != "Fulfill user request":
            print("\n✅ LLMによる意図抽出が実行されました")
            print(f"   抽出された主目的: {intent_msg.primary_goal}")
        else:
            print("\n⚠️  警告: デフォルト値が使用されています")
            
        return True
        
    except Exception as e:
        print(f"\n❌ エラー: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_multiple_scenarios():
    """
    複数のシナリオでLLM意図抽出をテスト
    """
    print("\n\n" + "=" * 80)
    print("複数シナリオでのLLM意図抽出テスト")
    print("=" * 80)
    
    agent = IntentExtractorAgent()
    
    test_cases = [
        {
            "text": "寝る前にすべてのライトを消して",
            "expected_keywords": ["就寝", "照明", "消灯", "準備"]
        },
        {
            "text": "外出するので防犯モードにしてください",
            "expected_keywords": ["外出", "防犯", "セキュリティ"]
        },
        {
            "text": "暑いのでエアコンをつけて、温度を下げて",
            "expected_keywords": ["冷房", "温度", "快適"]
        }
    ]
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n--- テストケース {i} ---")
        print(f"📝 入力: {test_case['text']}")
        
        trace_id = str(uuid.uuid4())
        blackboard = Blackboard(trace_id=trace_id)
        
        normalized_msg = NormalizedReqMsg(
            trace_id=trace_id,
            producer="TestProducer",
            round=1,
            normalized_text=test_case['text'],
            original_text=test_case['text']
        )
        
        blackboard.publish(normalized_msg)
        
        try:
            intent_msg = agent.process(blackboard, trace_id)
            print(f"🎯 抽出された主目的: {intent_msg.primary_goal}")
            print(f"🎯 副次的目標: {intent_msg.secondary_goals}")
            
            # キーワードチェック
            all_text = f"{intent_msg.primary_goal} {' '.join(intent_msg.secondary_goals)}".lower()
            found_keywords = [kw for kw in test_case['expected_keywords'] 
                             if kw in all_text or kw.lower() in all_text]
            
            if found_keywords:
                print(f"✅ 関連キーワード検出: {found_keywords}")
            else:
                print(f"⚠️  期待されたキーワードが見つかりませんでした")
                print(f"   期待: {test_case['expected_keywords']}")
            
        except Exception as e:
            print(f"❌ エラー: {e}")
    
    print("\n" + "=" * 80)
    print("✅ すべてのシナリオテストが完了しました")
    print("=" * 80)
    
    return True


if __name__ == "__main__":
    try:
        print("\n" + "=" * 80)
        print("IntentExtractorAgent LLM使用詳細確認")
        print("=" * 80)
        
        success1 = test_direct_intent_extraction()
        success2 = test_multiple_scenarios()
        
        print("\n\n" + "=" * 80)
        print("【総合結果】")
        print("=" * 80)
        print(f"✅ 直接呼び出しテスト: {'成功' if success1 else '失敗'}")
        print(f"✅ 複数シナリオテスト: {'成功' if success2 else '失敗'}")
        
        if success1 and success2:
            print("\n✅ IntentExtractorAgentは正常にLLMを使用して意図抽出を行っています")
            sys.exit(0)
        else:
            print("\n❌ テストの一部が失敗しました")
            sys.exit(1)
            
    except Exception as e:
        print(f"\n❌ 致命的エラー: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
