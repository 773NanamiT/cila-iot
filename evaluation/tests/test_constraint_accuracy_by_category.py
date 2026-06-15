#!/usr/bin/env python3
"""
Test script to verify constraint accuracy by category functionality.

This script loads a sample combined CSV and computes constraint accuracy
metrics grouped by ViolationType.
"""

import sys
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from evaluation.metrics.core import compute_constraint_accuracy_by_category


def test_category_computation():
    """Test the category-based constraint accuracy computation."""
    
    # Sample test data
    test_rows = [
        {
            "scenario_id": "S001",
            "hard_gold": "True",
            "hard_pred": "True",
            "soft_gold": "False",
            "soft_pred": "False",
            "cons_gold": "False",
            "cons_pred": "False",
        },
        {
            "scenario_id": "S002",
            "hard_gold": "True",
            "hard_pred": "False",
            "soft_gold": "False",
            "soft_pred": "False",
            "cons_gold": "False",
            "cons_pred": "False",
        },
        {
            "scenario_id": "S010",
            "hard_gold": "False",
            "hard_pred": "False",
            "soft_gold": "True",
            "soft_pred": "True",
            "cons_gold": "False",
            "cons_pred": "False",
        },
    ]
    
    # Compute metrics by category
    scenarios_dir = PROJECT_ROOT / "evaluation" / "datasets" / "auto_scenarios_sets"
    
    print("Testing constraint accuracy by category...")
    print(f"Scenarios directory: {scenarios_dir}")
    print(f"Test rows: {len(test_rows)}")
    print()
    
    try:
        results = compute_constraint_accuracy_by_category(test_rows, scenarios_dir)
        
        print("Results:")
        print("-" * 60)
        for category, metrics in sorted(results.items()):
            if metrics.get("count", 0) == 0:
                continue
            print(f"\n{category}:")
            print(f"  Count: {metrics['count']}")
            print(f"  TP: {metrics['accuracy_tp']}")
            print(f"  FN: {metrics['accuracy_fn']}")
            print(f"  Accuracy: {metrics['accuracy']:.4f}")
        
        print("\n" + "=" * 60)
        print("Test completed successfully!")
        return 0
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(test_category_computation())
