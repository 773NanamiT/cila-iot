#!/usr/bin/env python3
"""
CILA Pipeline 使用例（型定義版 - 非推奨）

警告: このファイルは旧APIを使用しており、非推奨です。
    型定義の仕様は現行実装で更新されています。
    新しい実装例は同階層の更新版サンプルを参照してください。

旧構成での型定義を活用した使用例です。
IDE補完と型チェッカーの恩恵を受けながら パイプラインを実行できます。

注意: 現行実装では以下が変更されています：
    - インポートパス: src.cila.agent.orchestration.pipeline
    - 3フェーズパイプライン（Understanding/Constraint Reasoning/Optimization）
    - LLM統合による柔軟な制約推論と最適化
"""

import sys
import os
from pathlib import Path

# プロジェクトルートをパスに追加
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

try:
    from src.cila.agent.orchestration.pipeline import CILAPipeline
except ImportError:
    # 後方互換性のためのフォールバック
    from src.cila.agent import CILAPipeline

from src.cila.types import UserRequestResult, ConstraintReasoningResult, AdjustmentResult


def example_basic_with_types():
    """基本的な使用例（型ヒント付き）"""
    print("=" * 70)
    print("Example 1: 基本的なパイプライン実行（型定義版）")
    print("=" * 70)
    
    # パイプラインの初期化
    pipeline = CILAPipeline(
        llm_backend="gpt-4.1-nano",
        max_optimization_depth=1,
        enable_logging=True
    )
    
    # テストデータ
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
    
    # 【重要】型定義により IDE補完が有効に
    if result.user_request_result:
        user_req: UserRequestResult = result.user_request_result
        print(f"\nLayer 1 (UserRequest):")
        print(f"  - User Command: {user_req.get('user_command', 'N/A')}")
        if 'parsed_commands' in user_req:
            print(f"  - Parsed Commands: {len(user_req['parsed_commands'])}件")
    
    if result.constraint_reasoning_result:
        constraint_req: ConstraintReasoningResult = result.constraint_reasoning_result
        print(f"\nLayer 2 (ConstraintReasoning):")
        if 'summary' in constraint_req:
            summary = constraint_req['summary']
            print(f"  - ハード制約違反: {summary.get('has_hard_conflict', False)}")
    
    if result.adjustment_result:
        adjustment: AdjustmentResult = result.adjustment_result
        print(f"\nLayer 3 (Adjustment):")
        print(f"  - 最適化済みコマンド: {adjustment.get('optimized_command', 'N/A')}")
    
    # タイミング情報
    print(f"\nLayer タイミング:")
    for layer, timing in result.layer_timings.items():
        print(f"  {layer}: {timing:.3f}秒")
    
    if result.completed_at and result.started_at:
        total_time = (result.completed_at - result.started_at).total_seconds()
        print(f"  合計: {total_time:.3f}秒")
    
    # to_dict() での完全な変換確認
    result_dict = result.to_dict()
    print(f"\nto_dict() 変換: {len(result_dict)} キー")


def example_type_safety():
    """型安全性の例"""
    print("\n\n" + "=" * 70)
    print("Example 2: 型安全性と IDE補完")
    print("=" * 70)
    
    pipeline = CILAPipeline(enable_logging=False)
    
    result = pipeline.execute(
        user_command="テレビをつけて",
        env={"time": "2024-01-01T10:00:00"},
        states={},
        critical_rules=[],
        flexible_rules=[],
        prompt_module_flexible="flexible_conflict",
        prompt_module_conflict="consistency"
    )
    
    print(f"\n✓ パイプライン実行完了: {result.request_id}")
    
    # 型ヒントを活用した安全なアクセス
    if result.user_request_result:
        # IDE が以下のキーを補完・チェック可能
        user_req: UserRequestResult = result.user_request_result
        
        user_command = user_req.get("user_command")
        parsed_commands = user_req.get("parsed_commands", [])
        
        print(f"\nユーザリクエスト:")
        print(f"  - コマンド: {user_command}")
        print(f"  - パース済みコマンド数: {len(parsed_commands)}")
        
        # 各パースされたコマンドの詳細
        for i, cmd in enumerate(parsed_commands, 1):
            device = cmd.get("device")
            action = cmd.get("action")
            print(f"    {i}. {device} → {action}")
    
    # to_dict() で完全なデータ構造を確認
    print(f"\n完全な結果（辞書形式）:")
    full_dict = result.to_dict()
    print(f"  - キー数: {len(full_dict)}")
    print(f"  - トップレベルキー: {list(full_dict.keys())}")


def example_type_checking():
    """型チェッカー対応の例"""
    print("\n\n" + "=" * 70)
    print("Example 3: mypy による型チェック")
    print("=" * 70)
    
    print("""
【このファイルで mypy チェック可能な項目】

1. UserRequestResult の型チェック：
   if result.user_request_result:
       user_req: UserRequestResult = result.user_request_result
       # IDE が get() の第1引数をチェック
       cmd = user_req.get("parsed_commands")

2. PipelineResult の dataclass 型チェック：
   - request_id: str (必須)
   - success: bool (デフォルト False)
   - errors: List[str] (デフォルト [])
   - etc.

3. to_dict() の戻り値の型安全性：
   result_dict: Dict[str, Any] = result.to_dict()

【実行方法】
$ mypy pipeline_typed_example.py

【期待される結果】
No issues found in 1 source file (またはレベル別エラー数)
    """)
    
    # 実際の使用例
    pipeline = CILAPipeline(enable_logging=False)
    
    result = pipeline.execute(
        user_command="エアコンを25度に設定",
        env={},
        states={},
        critical_rules=[],
        flexible_rules=[],
        prompt_module_flexible="flexible_conflict",
        prompt_module_conflict="consistency"
    )
    
    # dataclass により自動生成された __repr__ が使える
    print(f"\nPipelineResult repr:")
    print(f"  {repr(result)}")
    
    # dataclass の __eq__ も使える
    print(f"\nPipelineResult equality:")
    result2 = pipeline.execute(
        user_command="エアコンを25度に設定",
        env={},
        states={},
        critical_rules=[],
        flexible_rules=[],
        prompt_module_flexible="flexible_conflict",
        prompt_module_conflict="consistency"
    )
    print(f"  result == result2: {result == result2}")
    print(f"  (異なる request_id なので False)")


def main():
    """メイン実行"""
    try:
        example_basic_with_types()
        example_type_safety()
        example_type_checking()
        
        print("\n" + "=" * 70)
        print("✅ すべての例が正常に実行されました")
        print("=" * 70)
        print("\n【次のステップ】")
        print("1. IDE で型ヒント補完を確認")
        print("   - result.user_request_result[...] を入力してヒント表示を確認")
        print("\n2. mypy で型チェック実行")
        print("   $ mypy examples/pipeline_typed_example.py")
        print("\n3. 他のコードにも型定義を適用")
        print("   - Layer 1/2/3 エージェントの出力型を定義")
        
    except Exception as e:
        print(f"\n❌ エラーが発生しました: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
