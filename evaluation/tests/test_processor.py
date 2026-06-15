import json
from pathlib import Path

from evaluation.analysis import processor


def test_summarize_pred_from_rows_simple():
    # craft a final row with JSON-wrapped conflict and final_proposal
    row = {
        "critical_conflict": json.dumps({"conflict": True}),
        "flexible_conflict": json.dumps({}),
        "consistency_result": json.dumps({}),
        "final_proposal": json.dumps({"final_proposal": "PROPOSED"}),
        "pred_intent": json.dumps(["intent1"]),
        "reason": "",
    }
    pred = processor.summarize_pred_from_rows([row])
    assert pred["violations"]["hard"] is True
    assert pred["adjustment_generated"] is True
    assert "intent1" in pred["intent"]


def test_build_gt_from_scenario_dir_reads_gold(tmp_path):
    # create evaluation_scenarios/<name>/gold.yaml under repo evaluation folder
    repo_root = Path(__file__).resolve().parents[2]
    scenario_root = repo_root / "evaluation" / "evaluation_scenarios" / "test_s001"
    scenario_root.mkdir(parents=True, exist_ok=True)
    gold = scenario_root / "gold.yaml"
    gold.write_text("violations:\n  hard: true\n", encoding="utf-8")

    res = processor.build_gt_from_scenario_dir(Path("test_s001"))
    assert isinstance(res, dict)
    assert res.get("violations") and res["violations"].get("hard") is True
