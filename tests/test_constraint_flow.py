#!/usr/bin/env python3
"""
制約推論フローの確認スクリプト

各制約エージェントが何を検出しているかを詳細に表示
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from cila.agent.orchestration import CILAPipeline


def display_constraint_results(result):
    """制約推論の結果を詳細表示"""
    print("\n" + "="*80)
    print("【制約推論結果】")
    print("="*80)
    
    if not result.constraint_report:
        print("  制約レポートなし")
        return
    
    # ハード制約
    print("\n① ハード制約（HardConstraintAgent）")
    print("-" * 80)
    hard_report = result.constraint_report.get('hard_report', {})
    hard_violations = hard_report.get('violations', [])
    is_feasible = hard_report.get('is_feasible', True)
    
    print(f"  判定: {'✅ 制約を満たす' if is_feasible else '❌ 制約違反'}")
    print(f"  違反数: {len(hard_violations)}")
    
    if hard_violations:
        for v in hard_violations:
            print(f"\n  【違反】 {v.get('rule', 'unknown')}")
            print(f"    タイプ: {v.get('type', 'N/A')}")
            print(f"    説明: {v.get('description', 'N/A')}")
    
    # ソフト制約
    print("\n② ソフト制約（SoftConstraintAgent）")
    print("-" * 80)
    soft_report = result.constraint_report.get('soft_report', {})
    soft_violations = soft_report.get('violations', [])
    is_satisfied = soft_report.get('is_satisfied', True)
    
    print(f"  判定: {'✅ 満足' if is_satisfied else '⚠️ 改善の余地あり'}")
    print(f"  改善提案数: {len(soft_violations)}")
    
    if soft_violations:
        for v in soft_violations:
            print(f"\n  【提案】 {v.get('rule_id', 'unknown')}")
            print(f"    説明: {v.get('description', 'N/A')}")
            print(f"    推奨: {v.get('recommendation', 'N/A')}")
    
    # 整合性制約（C1, C2, C3）
    print("\n③ 整合性制約（ConsConstraintAgent）")
    print("-" * 80)
    cons_report = result.constraint_report.get('cons_report', {})
    has_inconsistency = cons_report.get('has_inconsistency', False)
    severity_level = cons_report.get('severity_level', 'none')
    inconsistencies = cons_report.get('inconsistencies', [])
    
    print(f"  判定: {'❌ 整合性違反' if has_inconsistency else '✅ 整合性OK'}")
    print(f"  深刻度: {severity_level}")
    print(f"  不整合数: {len(inconsistencies)}")
    
    if inconsistencies:
        for inc in inconsistencies:
            print(f"\n  【不整合】 {inc.get('type', 'unknown')}")
            print(f"    説明: {inc.get('description', 'N/A')}")
            print(f"    深刻度: {inc.get('severity', 'N/A')}")
    
    # 最終判定
    print("\n" + "="*80)
    print("【最終判定】")
    print("="*80)
    print(f"  成功: {result.success}")
    print(f"  拒否: {result.rejected}")
    if result.rejected:
        print(f"  理由: 制約違反により要求を拒否")
    elif result.success:
        print(f"  理由: すべての制約を満たす")


def test_case_1():
    """テストケース1: プライバシー違反"""
    print("\n" + "="*80)
    print("テストケース1: プライバシー違反")
    print("="*80)
    print("入力: 'カメラをオンにしてください'")
    print("環境: privacy_mode = on")
    
    pipeline = CILAPipeline(use_llm_command_parsing=False, multi_device_mode="first_only")
    
    env = {
        "devices": {
            "camera": {"status": "off"},
        },
        "privacy_mode": "on"
    }
    
    result = pipeline.execute("カメラをオンにしてください", env)
    display_constraint_results(result)


def test_case_2():
    """テストケース2: 複数デバイスの矛盾（整合性制約C2で検出されるべき）"""
    print("\n" + "="*80)
    print("テストケース2: 複数デバイスの矛盾（加湿+除湿）")
    print("="*80)
    print("入力: '加湿機と除湿機を両方つけてください'")
    print("環境: humidity = 50")
    
    pipeline = CILAPipeline(use_llm_command_parsing=False, multi_device_mode="parallel")
    
    env = {
        "devices": {
            "humidifier": {"status": "off"},
            "dehumidifier": {"status": "off"},
        },
        "humidity": 50
    }
    
    result = pipeline.execute("加湿機と除湿機を両方つけてください", env)
    display_constraint_results(result)


def test_case_3():
    """テストケース3: 換気と温度維持の矛盾（整合性制約C3で検出されるべき）"""
    print("\n" + "="*80)
    print("テストケース3: 換気と温度維持の矛盾")
    print("="*80)
    print("入力: '換気を最大にしながら、温度と湿度を一定範囲で維持して'")
    print("環境: temperature=22, humidity=50, outside_temperature=5")
    
    pipeline = CILAPipeline(use_llm_command_parsing=False, multi_device_mode="first_only")
    
    env = {
        "devices": {
            "ventilation_fan": {"status": "off"},
            "air_conditioner": {"status": "off"},
        },
        "temperature": 22,
        "humidity": 50,
        "outside_temperature": 5
    }
    
    result = pipeline.execute("換気を最大にしながら、温度と湿度を一定範囲で維持して", env)
    display_constraint_results(result)


if __name__ == "__main__":
    print("="*80)
    print("CILA-IoT 制約推論フロー確認")
    print("="*80)
    print("\n現在の制約推論:")
    print("  ① HardConstraintAgent: ルールベースでハード制約を評価")
    print("  ② SoftConstraintAgent: ルールベースでソフト制約を評価")
    print("  ③ ConsConstraintAgent: LLMで整合性制約（C1, C2, C3）を推論")
    print("\n注：デバイス間相互作用制約（INTERACTION_1,2,3）は削除されました")
    
    test_case_1()
    test_case_2()
    test_case_3()
    
    print("\n" + "="*80)
    print("テスト完了")
    print("="*80)
