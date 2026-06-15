from __future__ import annotations

import os
import shutil
from pathlib import Path
from ruamel.yaml import YAML
from ruamel.yaml.comments import CommentedMap
from typing import Sequence


yaml_ruamel = YAML()
yaml_ruamel.preserve_quotes = True
yaml_ruamel.indent(mapping=2, sequence=4, offset=2)


def load_yaml_ruamel(path: str | Path):
    with open(path, "r", encoding="utf-8") as f:
        return yaml_ruamel.load(f)


def save_yaml_ruamel(path: str | Path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        yaml_ruamel.dump(data, f)


def _extract_rules(rule_list, ids: Sequence[str]):
    idset = {str(x) for x in (ids or [])}
    return [r for r in (rule_list or []) if str(r.get("id")) in idset]


def _ensure_dir(p: str | Path):
    Path(p).mkdir(parents=True, exist_ok=True)


def _process_one(
    input_path: str | Path,
    scenarios_root: str | Path,
    hard_rules,
    soft_rules,
    consis_rules_path: str | Path,
):
    scenario = load_yaml_ruamel(input_path)
    sid = scenario["ScenarioID"]
    sid_lower = str(sid).lower()

    out_dir = Path(scenarios_root) / sid_lower
    _ensure_dir(out_dir)

    scenario_yaml = CommentedMap()
    scenario_yaml["ScenarioID"] = scenario["ScenarioID"]
    scenario_yaml["Name"] = scenario["Name"]
    scenario_yaml["Description"] = scenario["Description"]
    scenario_yaml["UserIntent"] = scenario["UserIntent"]
    scenario_yaml["UserCommands"] = scenario["UserCommands"]
    scenario_yaml["ApplicableConstraints"] = scenario["ApplicableConstraints"]
    scenario_yaml["ConstraintEvaluation"] = scenario["ConstraintEvaluation"]

    # ConsistencyViolationReasonsを追加
    if "ConsistencyViolationReasons" in scenario:
        scenario_yaml["ConsistencyViolationReasons"] = scenario["ConsistencyViolationReasons"]

    gold = CommentedMap()
    gold["ViolatedConstraints"] = scenario["GoldLabels"]["ViolatedConstraints"]
    # ExpectedDeviceOperationsをgold.yamlに追加
    if "ExpectedDeviceOperations" in scenario:
        gold["ExpectedDeviceOperations"] = scenario["ExpectedDeviceOperations"]
    scenario_yaml["GoldLabels"] = gold

    save_yaml_ruamel(out_dir / "scenario.yaml", scenario_yaml)

    save_yaml_ruamel(out_dir / "env.yaml", scenario["Environment"])
    save_yaml_ruamel(out_dir / "states.yaml", scenario["DevicesInitialState"])
    
    # DevicesActionsをdevices.yamlに保存
    if "DevicesActions" in scenario:
        save_yaml_ruamel(out_dir / "devices.yaml", scenario["DevicesActions"])

    hard_ids = scenario["ApplicableConstraints"].get("Hard", [])
    extracted_hard = _extract_rules(hard_rules, hard_ids)
    save_yaml_ruamel(out_dir / "critical_rules.yaml", extracted_hard)

    soft_ids = scenario["ApplicableConstraints"].get("Soft", [])
    extracted_soft = _extract_rules(soft_rules, soft_ids)
    for r in extracted_soft:
        try:
            if isinstance(r, dict) and "rule" not in r:
                text = r.get("recommendation") or r.get("name") or ""
                r["rule"] = text
        except Exception:
            pass
    save_yaml_ruamel(out_dir / "flexible_rules.yaml", extracted_soft)

    shutil.copy(str(consis_rules_path), str(out_dir / "consistency_rules.yaml"))

    user_req = CommentedMap()
    user_req["ScenarioID"] = scenario["ScenarioID"]
    user_req["UserIntent"] = scenario["UserIntent"]
    user_req["UserCommands"] = scenario["UserCommands"]
    save_yaml_ruamel(out_dir / "user_request.yaml", user_req)

    gold_out = CommentedMap()
    violations = {"hard": False, "soft": False, "consistency": False}

    gl = scenario.get("GoldLabels") or {}
    violated_constraints = gl.get("ViolatedConstraints")

    norm_ids: list[str] = []
    if isinstance(violated_constraints, dict):
        for key in ("Hard", "hard", "Soft", "soft", "Consistency", "consistency"):
            lst = violated_constraints.get(key)
            if not lst:
                continue
            for v in lst:
                if isinstance(v, str):
                    norm_ids.append(str(v))
                elif isinstance(v, dict):
                    vid = v.get("id") or v.get("ID") or v.get("constraint")
                    if vid:
                        norm_ids.append(str(vid))
    elif isinstance(violated_constraints, list):
        for v in violated_constraints:
            if isinstance(v, str):
                norm_ids.append(v)
            elif isinstance(v, dict):
                vid = v.get("id") or v.get("ID") or v.get("constraint")
                if vid:
                    norm_ids.append(str(vid))

    for nid in norm_ids:
        up = str(nid).upper()
        if up.startswith("H"):
            violations["hard"] = True
        elif up.startswith("S"):
            violations["soft"] = True
        elif up.startswith("C"):
            violations["consistency"] = True

    adjustment_needed = None
    if "AdjustmentNeeded" in gl:
        try:
            adjustment_needed = bool(gl.get("AdjustmentNeeded"))
        except Exception:
            adjustment_needed = None

    resolved = None
    ce = scenario.get("ConstraintEvaluation") or {}
    if isinstance(ce, dict) and "Resolved" in ce:
        try:
            resolved = bool(ce.get("Resolved"))
        except Exception:
            resolved = None

    intents = []
    ui = scenario.get("UserIntent")
    if ui:
        if isinstance(ui, list):
            intents = ui
        else:
            intents = [ui]

    gold_out["violations"] = violations
    gold_out["adjustment_needed"] = adjustment_needed
    gold_out["resolved"] = resolved
    gold_out["intent"] = intents
    gold_out["raw_goldlabels"] = gl
    
    # ExpectedDeviceOperationsをgold.yamlに追加
    if "ExpectedDeviceOperations" in scenario:
        gold_out["ExpectedDeviceOperations"] = scenario["ExpectedDeviceOperations"]

    save_yaml_ruamel(out_dir / "gold.yaml", gold_out)

    print(f"[OK] Processed {sid} → {out_dir}")


def split_all(
    datasets_root: str | Path = "datasets/auto_scenarios_sets",
    scenarios_root: str | Path = "evaluation_scenarios/auto_scenarios_sets",
    hard_rules_path: str | Path = "datasets/auto_scenarios_sets/_meta/rules/hard.yaml",
    soft_rules_path: str | Path = "datasets/auto_scenarios_sets/_meta/rules/soft.yaml",
    consis_rules_path: str | Path = "datasets/auto_scenarios_sets/_meta/rules/consis.yaml",
):
    hard_rules = load_yaml_ruamel(hard_rules_path)
    soft_rules = load_yaml_ruamel(soft_rules_path)

    _ensure_dir(scenarios_root)

    # v8形式: YAMLファイルが直下にある
    for fname in sorted(os.listdir(datasets_root)):
        file_path = Path(datasets_root) / fname
        if file_path.is_file() and fname.endswith(".yaml"):
            _process_one(file_path, scenarios_root, hard_rules, soft_rules, consis_rules_path)
        elif file_path.is_dir() and fname != "_meta":
            # v7形式互換: フォルダ内のYAMLも処理
            for sub_fname in sorted(os.listdir(file_path)):
                if not sub_fname.endswith(".yaml"):
                    continue
                input_file = file_path / sub_fname
                _process_one(input_file, scenarios_root, hard_rules, soft_rules, consis_rules_path)

    print("\n=== 全シナリオの構造化出力が完了しました ===")
