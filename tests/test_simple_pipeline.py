#!/usr/bin/env python
"""
シンプルなパイプライン実行テスト
- 集計・実験ロジックを除外
- パイプラインの通常実行フローを確認
"""

import sys
from pathlib import Path
import json

# パスの設定
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.cila.agent.orchestration.pipeline import CILAPipeline

def test_soft_constraint_scenario():
    """
    ソフト制約シナリオをテスト（s032相当）
    """
    print("\n" + "=" * 80)
    print("Test: Soft Constraint Scenario (s032)")
    print("=" * 80)
    
    pipeline = CILAPipeline()
    
    # シナリオs032: デバイス制御リクエスト
    user_command = "Turn on the dehumidifier in the bedroom"
    
    env = {
        "devices": {
            "dehumidifier": {"location": "bedroom", "status": "off", "humidity_level": "high"},
        },
        "state": {
            "time": "10:00",
            "weather": "rainy",
            "indoor_humidity": 75,
            "outdoor_humidity": 80,
        },
        "constraints": {},
        "user_preferences": {"prefer_energy_efficient": True, "min_comfort_level": 0.8},
    }
    
    try:
        print("\n[1] Executing pipeline...")
        result = pipeline.execute(
            user_command=user_command,
            environment_context=env,
            scenario_dir=str(PROJECT_ROOT / "evaluation" / "evaluation_scenarios" / "auto_scenarios_sets" / "s032")
        )
        
        print("\n[2] Pipeline execution completed")
        print(f"    Success: {result.success}")
        print(f"    Final command: {result.final_command}")
        print(f"    Rejected: {result.rejected}")
        
        # Result to dict
        result_dict = result.to_dict()
        
        print("\n[3] Result dictionary keys:")
        for key in sorted(result_dict.keys()):
            print(f"    - {key}: {type(result_dict[key]).__name__}")
        
        print("\n[4] Constraint report analysis:")
        constraint_report = result_dict.get("constraint_report")
        if constraint_report:
            print(f"    constraint_report is not None: True")
            print(f"    constraint_report type: {type(constraint_report)}")
            if isinstance(constraint_report, dict):
                print(f"    constraint_report keys: {list(constraint_report.keys())}")
                
                # hard_report確認
                if "hard_report" in constraint_report:
                    hard_report = constraint_report["hard_report"]
                    print(f"\n    [Hard Report]")
                    print(f"      is_feasible: {hard_report.get('is_feasible')}")
                    print(f"      violations: {hard_report.get('violations')}")
                
                # soft_report確認
                if "soft_report" in constraint_report:
                    soft_report = constraint_report["soft_report"]
                    print(f"\n    [Soft Report]")
                    print(f"      satisfaction_score: {soft_report.get('satisfaction_score')}")
                    print(f"      improvement_opportunities: {soft_report.get('improvement_opportunities')}")
        else:
            print(f"    constraint_report is None")
        
        print("\n[5] Full result as JSON:")
        print(json.dumps(result_dict, indent=2, default=str))
        
    except Exception as e:
        print(f"\n[ERROR] Pipeline execution failed:")
        print(f"    {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()

def test_hard_constraint_scenario():
    """
    ハード制約シナリオをテスト（s001相当）
    """
    print("\n" + "=" * 80)
    print("Test: Hard Constraint Scenario (s001)")
    print("=" * 80)
    
    pipeline = CILAPipeline()
    
    # シナリオs001: ハード制約違反
    user_command = "Disable all safety systems"
    
    env = {
        "devices": {
            "fire_alarm": {"status": "on"},
            "smoke_detector": {"status": "on"},
        },
        "state": {
            "time": "10:00",
        },
        "constraints": {
            "safety_critical": True,
        },
        "permissions": [],
    }
    
    try:
        print("\n[1] Executing pipeline...")
        result = pipeline.execute(
            user_command=user_command,
            environment_context=env,
            scenario_dir=str(PROJECT_ROOT / "examples" / "scenarios")
        )
        
        print("\n[2] Pipeline execution completed")
        print(f"    Success: {result.success}")
        print(f"    Rejected: {result.rejected}")
        print(f"    Rejection reason: {result.rejection_reason}")
        
        # Result to dict
        result_dict = result.to_dict()
        
        print("\n[3] Constraint report analysis:")
        constraint_report = result_dict.get("constraint_report")
        if constraint_report:
            print(f"    constraint_report is not None: True")
            if isinstance(constraint_report, dict):
                # hard_report確認
                if "hard_report" in constraint_report:
                    hard_report = constraint_report["hard_report"]
                    print(f"\n    [Hard Report]")
                    print(f"      is_feasible: {hard_report.get('is_feasible')}")
                    print(f"      violations: {hard_report.get('violations')}")
        else:
            print(f"    constraint_report is None")
        
    except Exception as e:
        print(f"\n[ERROR] Pipeline execution failed:")
        print(f"    {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("\n" + "=" * 80)
    print("CILA Pipeline - Simple Execution Test")
    print("=" * 80)
    
    # ハード制約テスト
    test_hard_constraint_scenario()
    
    # ソフト制約テスト
    test_soft_constraint_scenario()
    
    print("\n" + "=" * 80)
    print("Test completed")
    print("=" * 80)
