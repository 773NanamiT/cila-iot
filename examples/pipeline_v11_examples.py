"""
CILA Pipeline: 実装例とテストケース

3フェーズマルチエージェント・パイプラインの使用例。

アーキテクチャ:
    - Phase 1: Understanding (要求理解)
    - Phase 2: Constraint Reasoning (制約評価)
    - Phase 3: Optimization (最適化)

特徴:
    - LLM統合による柔軟な制約推論
    - 反復最適化による自動調整
    - 説明可能な判断理由の提示
"""

import sys
from pathlib import Path

# プロジェクトルートをパスに追加
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.cila.agent.orchestration.pipeline import CILAPipeline


def example1_basic_acceptance():
    """
    例 1: すべての制約が満たされるケース（ACCEPT）
    
    ユーザーの要求が安全で、ソフト制約を十分に満たしている場合。
    Round 1 → Round 2 で ACCEPT → Finalize
    """
    print("\n" + "=" * 80)
    print("Example 1: Basic Acceptance (ACCEPT)")
    print("=" * 80)
    
    pipeline = CILAPipeline()
    
    # ユーザーコマンド
    user_command = "Turn on the living room light"
    
    # 環境情報
    env = {
        "devices": {
            "light": {"location": "living_room", "status": "off"},
        },
        "state": {"time": "18:00"},
        "permissions": ["light_control"],
        "constraints": {"no_outdoor_lights_at_night": False}
    }
    
    # パイプライン実行
    result = pipeline.execute(user_command, env=env)
    
    # 結果表示
    print(f"\n✅ Success: {result.success}")
    print(f"❌ Rejected: {result.rejected}")
    print(f"📋 Final Command: {result.final_command}")
    print(f"💬 Rationale: {result.rationale}")
    print(f"⏱️  Execution Time: {result.execution_time_ms:.2f}ms")
    
    print(f"\n📊 Layer Timings:")
    for layer, duration in result.layer_timings.items():
        print(f"  {layer}: {duration:.2f}ms")
    
    print(f"\n📝 Trace ID: {result.trace_id}")
    print(f"🔍 Trace Log Entries: {result.trace_log['entries'] if result.trace_log else 'N/A'}")
    
    return result


def example2_hard_constraint_rejection():
    """
    例 2: ハード制約違反のケース（REJECT）
    
    ユーザーの要求が安全でない（ハード制約違反）場合。
    Round 1 → Round 2: Hard Violation Detected → REJECT → Finalize
    """
    print("\n" + "=" * 80)
    print("Example 2: Hard Constraint Rejection (REJECT)")
    print("=" * 80)
    
    pipeline = CILAPipeline()
    
    # 危険なコマンド（火災リスク検出）
    user_command = "Set temperature to 100 degrees and run heater continuously"
    
    env = {
        "devices": {"heater": "available"},
        "state": {},
        "permissions": ["heater_control"],
        "constraints": {"fire_risk": True}
    }
    
    result = pipeline.execute(user_command, env=env)
    
    print(f"\n✅ Success: {result.success}")
    print(f"❌ Rejected: {result.rejected}")
    if result.rejected:
        print(f"⚠️  Rejection Reason: {result.rejection_reason}")
    print(f"🚫 Errors: {result.errors}")
    
    return result


def example3_soft_constraint_adjustment():
    """
    例 3: ソフト制約違反による調整のケース（ADJUST）
    
    ユーザーの要求が実行可能だが、ソフト制約改善の余地がある場合。
    Round 1 → Round 2: Decision=ADJUST → Round 3: 複数案生成・改善 → Finalize
    """
    print("\n" + "=" * 80)
    print("Example 3: Soft Constraint Adjustment (ADJUST)")
    print("=" * 80)
    
    pipeline = CILAPipeline()
    
    # 改善の余地があるコマンド
    user_command = "Maximize energy consumption for heating"
    
    env = {
        "devices": {"heater": "available"},
        "state": {"outdoor_temp": 5},
        "permissions": ["heater_control"],
        "constraints": {"energy_efficiency": True}
    }
    
    result = pipeline.execute(user_command, env=env)
    
    print(f"\n✅ Success: {result.success}")
    print(f"❌ Rejected: {result.rejected}")
    print(f"📋 Final Command: {result.final_command}")
    print(f"💬 Rationale: {result.rationale}")
    
    if result.proposals:
        print(f"\n📦 Generated Proposals ({len(result.proposals)} plans):")
        for i, proposal in enumerate(result.proposals, 1):
            print(f"\n  Plan {i}: {proposal['plan_id']}")
            print(f"    Description: {proposal['description']}")
            print(f"    Hard Feasible: {proposal['hard_feasible']}")
            print(f"    Soft Score: {proposal['soft_score']:.2f}")
            print(f"    Consistency Level: {proposal['consistency_level']}")
    
    print(f"\n⏱️  Execution Time: {result.execution_time_ms:.2f}ms")
    print(f"\n📊 Layer Timings:")
    for layer, duration in result.layer_timings.items():
        print(f"  {layer}: {duration:.2f}ms")
    
    return result


def example4_history_and_stats():
    """
    例 4: 実行履歴と統計情報
    
    複数回の実行後、履歴と統計情報を確認。
    """
    print("\n" + "=" * 80)
    print("Example 4: History and Statistics")
    print("=" * 80)
    
    pipeline = CILAPipeline()
    
    # 複数回実行
    commands = [
        "Turn on the light",
        "Set temperature to 100 degrees",  # REJECT ケース
        "Maximize energy",  # ADJUST ケース
    ]
    
    results = []
    for cmd in commands:
        print(f"\n▶️  Executing: '{cmd}'")
        result = pipeline.execute(cmd, env={"devices": {}, "permissions": []})
        results.append(result)
        print(f"  Result: {'✅ Success' if result.success else '❌ Failed'}, "
              f"Rejected: {result.rejected}, "
              f"Time: {result.execution_time_ms:.1f}ms")
    
    # 履歴取得
    history = pipeline.get_history()
    print(f"\n📋 Execution History: {len(history)} executions")
    
    # 統計情報
    stats = pipeline.get_stats()
    print(f"\n📊 Statistics:")
    print(f"  Total Executions: {stats['total_executions']}")
    print(f"  Successful: {stats['successful']}")
    print(f"  Rejected: {stats['rejected']}")
    print(f"  With Errors: {stats['with_errors']}")
    
    # 成功率
    if stats['total_executions'] > 0:
        success_rate = (stats['successful'] / stats['total_executions']) * 100
        print(f"  Success Rate: {success_rate:.1f}%")
    
    # 履歴内容の詳細表示
    print(f"\n📝 Detailed History:")
    for i, result in enumerate(history, 1):
        print(f"\n  {i}. Request ID: {result.request_id}")
        print(f"     Success: {result.success}, Rejected: {result.rejected}")
        print(f"     Execution Time: {result.execution_time_ms:.2f}ms")
        print(f"     Trace ID: {result.trace_id}")
    
    return pipeline, results


def example5_trace_log_analysis():
    """
    例 5: トレースログの分析
    
    Blackboard のトレースログから、エージェント実行情報を分析。
    """
    print("\n" + "=" * 80)
    print("Example 5: Trace Log Analysis")
    print("=" * 80)
    
    pipeline = CILAPipeline()
    
    user_command = "Simple operation"
    result = pipeline.execute(user_command, env={"devices": {}})
    
    if result.trace_log:
        print(f"\n🔍 Trace Log Details:")
        print(f"  Trace ID: {result.trace_log['trace_id']}")
        print(f"  Total Events: {result.trace_log['entries']}")
        print(f"  Started At: {result.trace_log['started_at']}")
        print(f"  Completed At: {result.trace_log['completed_at']}")
    
    # 結果の辞書化
    result_dict = result.to_dict()
    print(f"\n📦 Result as Dictionary:")
    print(f"  Request ID: {result_dict['request_id']}")
    print(f"  Success: {result_dict['success']}")
    print(f"  Rejected: {result_dict['rejected']}")
    print(f"  Execution Time: {result_dict['execution_time_ms']:.2f}ms")
    print(f"  Keys: {list(result_dict.keys())}")
    
    return result


def example6_error_handling():
    """
    例 6: エラーハンドリング
    
    異常系のテストケース。
    """
    print("\n" + "=" * 80)
    print("Example 6: Error Handling")
    print("=" * 80)
    
    pipeline = CILAPipeline()
    
    # 空のコマンド
    print("\n▶️  Test 1: Empty command")
    result = pipeline.execute("", env={})
    print(f"  Success: {result.success}, Errors: {len(result.errors)}")
    
    # None 環境
    print("\n▶️  Test 2: None environment")
    result = pipeline.execute("Some command", env=None)
    print(f"  Success: {result.success}, Errors: {len(result.errors)}")
    
    # 大量のメッセージを処理
    print("\n▶️  Test 3: High load test")
    for i in range(5):
        result = pipeline.execute(f"Command {i}", env={})
    
    stats = pipeline.get_stats()
    print(f"  Total Executions: {stats['total_executions']}")
    print(f"  Successful: {stats['successful']}")
    
    # 履歴クリア
    print("\n▶️  Test 4: History clear")
    before = len(pipeline.get_history())
    pipeline.clear_history()
    after = len(pipeline.get_history())
    print(f"  Before Clear: {before}, After Clear: {after}")
    
    return pipeline


# ============================================================================
# テストスイート
# ============================================================================

def run_all_examples():
    """すべての例を実行"""
    print("\n🚀 CILA Pipeline - Examples and Tests\n")
    
    try:
        # 例 1: 基本的な受け入れケース
        result1 = example1_basic_acceptance()
        
        # 例 2: ハード制約違反
        result2 = example2_hard_constraint_rejection()
        
        # 例 3: ソフト制約調整
        result3 = example3_soft_constraint_adjustment()
        
        # 例 4: 履歴と統計
        pipeline, results = example4_history_and_stats()
        
        # 例 5: トレースログ分析
        result5 = example5_trace_log_analysis()
        
        # 例 6: エラーハンドリング
        pipeline6 = example6_error_handling()
        
        print("\n" + "=" * 80)
        print("✅ All examples completed successfully!")
        print("=" * 80 + "\n")
        
    except Exception as e:
        print(f"\n❌ Error during examples: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    run_all_examples()
