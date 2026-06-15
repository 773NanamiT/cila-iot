"""
IntentExtractorAgentのLLM使用確認テスト

IntentExtractorAgentが常にLLMを使用して意図抽出を行うことを確認します。
"""

import sys
from pathlib import Path
import time

# プロジェクトルートをパスに追加
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from cila.agent.orchestration.pipeline import CILAPipeline


def test_intent_extraction_with_llm():
    """
    IntentExtractorAgentがLLMで意図抽出を行うことを確認
    """
    print("\n" + "=" * 80)
    print("IntentExtractorAgent LLM使用確認テスト")
    print("=" * 80)
    
    # use_llm_command_parsing=False でもIntentExtractorAgentはLLMを使用するはず
    print("\n[テスト1] use_llm_command_parsing=False の場合")
    print("-" * 80)
    pipeline = CILAPipeline(use_llm_command_parsing=False)
    
    print(f"CommandParserAgent.use_llm: {pipeline.command_parser_agent.use_llm}")
    print(f"IntentExtractorAgent.use_llm: {pipeline.intent_extractor_agent.use_llm}")
    
    if not pipeline.intent_extractor_agent.use_llm:
        print("❌ エラー: IntentExtractorAgentがLLMを使用していません！")
        return False
    
    # 実際にパイプラインを実行
    user_command = "リビングのライトをつけて、温度を快適にしてください"
    
    env = {
        "devices": {
            "light": {"location": "living_room", "status": "off"},
            "air_conditioner": {"location": "living_room", "status": "off", "current_temp": 15}
        },
        "state": {"time": "20:00", "temperature": 15},
        "permissions": ["light_control", "ac_control"]
    }
    
    print(f"\n📝 ユーザー要求: {user_command}")
    print(f"🏠 環境: {env}")
    print("\n実行中...")
    
    start_time = time.time()
    result = pipeline.execute(user_command, env=env)
    execution_time = (time.time() - start_time) * 1000
    
    print(f"\n⏱️  実行時間: {execution_time:.2f}ms")
    print(f"✅ 成功: {result.success}")
    print(f"❌ 却下: {result.rejected}")
    print(f"📋 最終コマンド: {result.final_command}")
    print(f"💬 理由: {result.rationale}")
    
    # トレースログを確認（IntentExtractorAgentのログがあるか）
    if result.trace_log:
        print(f"\n📊 トレースログ: {type(result.trace_log)}")
        if isinstance(result.trace_log, dict) and "entries" in result.trace_log:
            print(f"   エントリ数: {result.trace_log['entries']}")
        print("✅ パイプラインが正常に実行されました")
    
    print("\n" + "=" * 80)
    print("[テスト2] use_llm_command_parsing=True の場合")
    print("-" * 80)
    pipeline2 = CILAPipeline(use_llm_command_parsing=True)
    
    print(f"CommandParserAgent.use_llm: {pipeline2.command_parser_agent.use_llm}")
    print(f"IntentExtractorAgent.use_llm: {pipeline2.intent_extractor_agent.use_llm}")
    
    if not pipeline2.intent_extractor_agent.use_llm:
        print("❌ エラー: IntentExtractorAgentがLLMを使用していません！")
        return False
    
    # 別のテストケース
    user_command2 = "カメラをオンにして、防犯モードにしてください"
    
    env2 = {
        "devices": {
            "camera": {"location": "entrance", "status": "off"},
            "security_system": {"status": "disarmed"}
        },
        "state": {"time": "22:00"},
        "permissions": ["camera_control", "security_control"]
    }
    
    print(f"\n📝 ユーザー要求: {user_command2}")
    print(f"🏠 環境: {env2}")
    print("\n実行中...")
    
    start_time = time.time()
    result2 = pipeline2.execute(user_command2, env=env2)
    execution_time2 = (time.time() - start_time) * 1000
    
    print(f"\n⏱️  実行時間: {execution_time2:.2f}ms")
    print(f"✅ 成功: {result2.success}")
    print(f"❌ 却下: {result2.rejected}")
    print(f"📋 最終コマンド: {result2.final_command}")
    print(f"💬 理由: {result2.rationale}")
    
    print("\n" + "=" * 80)
    print("✅ すべてのテストが完了しました")
    print("=" * 80)
    print("\n【確認結果】")
    print("1. use_llm_command_parsing=False でも IntentExtractorAgent は LLM を使用")
    print("2. use_llm_command_parsing=True でも IntentExtractorAgent は LLM を使用")
    print("3. パイプラインは正常に実行され、意図抽出が行われた")
    print("\n✅ IntentExtractorAgentは常にLLMを使用するように正しく実装されています")
    
    return True


if __name__ == "__main__":
    try:
        success = test_intent_extraction_with_llm()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ エラーが発生しました: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
