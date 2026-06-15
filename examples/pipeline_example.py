#!/usr/bin/env python3
"""
CILA Pipeline 使用例（非推奨 - 新しい実装例を使用してください）

このスクリプトは旧APIを使用しています。
新しいAPIについては同階層の更新版サンプルを参照してください。

注意: このファイルは後方互換性のために残されていますが、
    現行の新機能（LLM統合、反復最適化など）には対応していません。
"""

import sys
import os
from pathlib import Path

# プロジェクトルートをパスに追加
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.cila.agent.orchestration.pipeline import CILAPipeline


def example_basic():
    """基本的な使用例"""
    print("=" * 70)
    print("Example 1: 基本的なパイプライン実行")
    print("=" * 70)
    
    # パイプラインの初期化
    pipeline = CILAPipeline(
        llm_backend="gpt-4.1-nano",
        max_optimization_depth=1,
        enable_logging=True
    )
    
    # シンプルなテストデータ
    user_command = "照明をつけて"
    env = {
        "time": "2024-01-01T10:00:00",
        "location": "living_room"
    }
    states = {
        "照明": {"status": "off", "brightness": 0}
    }
    critical_rules = []
    flexible_rules = []
    
    # パイプライン実行
    result = pipeline.execute(
        user_command=user_command,
        env=env,
        states=states,
        critical_rules=critical_rules,
        flexible_rules=flexible_rules,
        prompt_module_flexible="flexible_conflict",
        prompt_module_conflict="consistency"
    )
    
    # 結果の表示
    print("\n" + "=" * 70)
    print("実行結果")
    print("=" * 70)
    print(f"Request ID: {result.request_id}")
    print(f"成功: {result.success}")
    print(f"リジェクト: {result.rejected}")
    print(f"最終コマンド: {result.final_command}")
    
    if result.rationale:
        print(f"理由: {', '.join(result.rationale)}")
    
    if result.errors:
        print(f"エラー: {', '.join(result.errors)}")
    
    # タイミング情報
    print(f"\nLayer タイミング:")
    for layer, timing in result.layer_timings.items():
        print(f"  {layer}: {timing:.3f}秒")
    
    total_time = (result.completed_at - result.started_at).total_seconds()
    print(f"  合計: {total_time:.3f}秒")


def example_with_constraints():
    """制約付きの実行例"""
    print("\n\n" + "=" * 70)
    print("Example 2: 制約付きパイプライン実行")
    print("=" * 70)
    
    pipeline = CILAPipeline(enable_logging=True)
    
    user_command = "エアコンを18度に設定"
    env = {
        "time": "2024-01-01T14:00:00",
        "temperature": 25
    }
    states = {
        "エアコン": {"status": "on", "temperature": 24}
    }
    
    # ハード制約: 18度以下は禁止（省エネ規制）
    critical_rules = [
        {
            "name": "省エネ規制",
            "description": "冷房時の設定温度は20度以上",
            "conditions": {
                "device": "エアコン",
                "action_type": "温度設定",
                "temperature_min": 20
            }
        }
    ]
    
    flexible_rules = []
    
    result = pipeline.execute(
        user_command=user_command,
        env=env,
        states=states,
        critical_rules=critical_rules,
        flexible_rules=flexible_rules,
        prompt_module_flexible="flexible_conflict",
        prompt_module_conflict="consistency"
    )
    
    print("\n" + "=" * 70)
    print("実行結果（制約違反のケース）")
    print("=" * 70)
    print(f"成功: {result.success}")
    print(f"リジェクト: {result.rejected}")
    
    if result.rejected:
        print("❌ ハード制約違反により実行が拒否されました")
        print(f"エラー: {', '.join(result.errors)}")
    
    if result.constraint_reasoning_result:
        summary = result.constraint_reasoning_result.get("summary", {})
        print(f"\n制約評価:")
        print(f"  ハード制約違反: {summary.get('has_hard_conflict', False)}")
        print(f"  ソフト制約違反: {summary.get('has_soft_conflict', False)}")
        print(f"  整合性違反: {summary.get('has_consistency_conflict', False)}")


def example_history():
    """履歴管理の例"""
    print("\n\n" + "=" * 70)
    print("Example 3: 履歴管理")
    print("=" * 70)
    
    pipeline = CILAPipeline(enable_logging=False)
    
    # 複数回の実行
    commands = [
        "照明をつけて",
        "エアコンを25度に設定",
        "テレビをつけて"
    ]
    
    env = {"time": "2024-01-01T10:00:00"}
    states = {}
    
    for cmd in commands:
        result = pipeline.execute(
            user_command=cmd,
            env=env,
            states=states,
            critical_rules=[],
            flexible_rules=[],
            prompt_module_flexible="flexible_conflict",
            prompt_module_conflict="consistency"
        )
        print(f"✓ 実行: {cmd} → {result.success}")
    
    # 履歴の確認
    history = pipeline.get_history()
    print(f"\n実行履歴: {len(history)} 件")
    
    for i, past_result in enumerate(history, 1):
        user_req = past_result.user_request_result.get("user_command", "N/A")
        duration = sum(past_result.layer_timings.values())
        print(f"  {i}. {user_req} ({duration:.3f}秒)")
    
    # 履歴のクリア
    pipeline.clear_history()
    print(f"\n履歴クリア後: {len(pipeline.get_history())} 件")


def main():
    """メイン実行"""
    try:
        example_basic()
        example_with_constraints()
        example_history()
        
        print("\n" + "=" * 70)
        print("すべての例が正常に実行されました")
        print("=" * 70)
        
    except Exception as e:
        print(f"\n❌ エラーが発生しました: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
