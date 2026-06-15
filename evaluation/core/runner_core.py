#!/usr/bin/env python3
"""Shared runner core used by evaluation CLI scripts.

Provides:
- `run_scenario_dir` : run a single scenario and export results
- `get_targets_from_args` : build scenario id list from CLI-style args
- `write_combined_results` : write combined CSV from per-scenario results
- `aggregate_and_export` : aggregate metrics and write Excel

Designed to centralize behavior so thin CLI wrappers remain small.
"""
from pathlib import Path
import sys
from datetime import datetime as _dt
import yaml
import csv

# ensure project root on sys.path
# when this module lives in evaluation/core, project root is parents[2]
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# 現行構成では interface/run_main を経由せず、パイプラインを直接呼び出す
# 互換性: 旧パスがあればそれを優先し、無ければ CILAPipeline を使用
try:  # 新パス（存在すれば利用）
    from src.cila.interface.execution_layer.run_main import run as cila_run  # type: ignore
except ModuleNotFoundError:
    try:  # 旧パス
        from src.cila.interface.run_main import run as cila_run  # type: ignore
    except ModuleNotFoundError:
        from src.cila.agent.orchestration.pipeline import CILAPipeline

        def cila_run(**kwargs):
            """Shim for evaluation: run pipeline and return dict-like result."""
            pipeline = CILAPipeline()
            
            # Load scenario-specific constraint rules if scenario_dir is provided
            scenario_dir = kwargs.get("scenario_dir")
            if scenario_dir:
                pipeline.load_scenario_constraint_rules(scenario_dir)
            
            result = pipeline.execute(
                user_command=kwargs.get("user_command", ""),
                env=kwargs.get("env"),
                states=kwargs.get("states"),
                critical_rules=kwargs.get("critical_rules"),
                flexible_rules=kwargs.get("flexible_rules"),
                prompt_module_flexible=kwargs.get("prompt_module_flexible"),
                prompt_module_conflict=kwargs.get("prompt_module_conflict"),
                devices_file=kwargs.get("devices_file"),
                test_mode=True,
            )
            # PipelineResult -> dict (for existing exporters)
            return result.to_dict()
from evaluation.exporters.csv_exporter import append_run_result, aggregate_metrics, DEFAULT_FIELDS
from evaluation.exporters.excel_exporter import write_excel_from_csvs


SCENARIOS_ROOT = PROJECT_ROOT / "evaluation" / "evaluation_scenarios" / "auto_scenarios_sets"


def load_yaml(path: Path):
    if not path.exists():
        return None
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def run_scenario_dir(sdir: Path, output_base: Path, prompt_module_flexible=None, prompt_module_conflict=None):
    """Run one scenario directory and export results to output_base/<scenario>/results.csv via append_run_result."""
    print(f"\n=== Running scenario: {sdir.name} ===")

    user_req = load_yaml(sdir / "user_request.yaml")
    if not user_req:
        print("⚠️ user_request.yaml が見つかりません。スキップします。")
        return

    env = load_yaml(sdir / "env.yaml") or {}
    states = load_yaml(sdir / "states.yaml") or {}
    critical_rules = load_yaml(sdir / "critical_rules.yaml") or {}
    flexible_rules = load_yaml(sdir / "flexible_rules.yaml") or {}

    commands = user_req.get("UserCommands") or []
    if isinstance(commands, str):
        commands = [commands]

    for idx, cmd in enumerate(commands, start=1):
        print(f"\n[Step {idx}]")
        print(f"User     : {cmd}")

        devices_path = sdir / "devices.yaml"
        devices_arg = str(devices_path) if devices_path.exists() else None

        result = cila_run(
            user_command=cmd,
            env=env,
            states=states,
            critical_rules=critical_rules,
            flexible_rules=flexible_rules,
            prompt_module_flexible=prompt_module_flexible,
            prompt_module_conflict=prompt_module_conflict,
            devices_file=devices_arg,
            scenario_dir=str(sdir),  # Pass scenario directory for rule loading
            test_mode=True
        )

        # Create human-friendly summary if not provided
        summary = result.get("summary")
        reason = result.get("reason")
        if not summary:
            if result.get("rejected"):
                summary = "REJECT"
                reason = reason or result.get("rejection_reason")
            else:
                # If final_command exists and no proposals, treat as ACCEPT; otherwise ADJUST
                if result.get("final_command") and not result.get("proposals"):
                    summary = "ACCEPT"
                else:
                    summary = "ADJUST"

        print(f"Result   : {summary}")
        if reason:
            print(f"Reason   : {reason}")
        
        # Debug: Display constraint reasoning details
        constraint_report = result.get("constraint_report")
        
        # Get the same values used for CSV export (use constraint_report first, fallback to legacy)
        if constraint_report:
            hard_report = constraint_report.get("hard_report", {})
            soft_report = constraint_report.get("soft_report", {})
            cons_report = constraint_report.get("cons_report", {})
            
            crit_raw = hard_report if hard_report else {}
            flex_raw = soft_report if soft_report else {}
            cons_raw = cons_report if cons_report else {}
        else:
            # Fallback to legacy fields
            feval = result.get("final_evaluation") or {}
            crit_raw = (feval.get("critical_conflict") if isinstance(feval, dict) and feval.get("critical_conflict") is not None
                        else (result.get("critical_conflict") or result.get("critical_conflict_result") or {}))
            flex_raw = {}
            cons_raw = {}
        
        if constraint_report:
            print("\n[制約推論の詳細]")
            
            # Hard constraints - use hard_report.violations directly
            hard_report = constraint_report.get("hard_report", {})
            hard_violations = hard_report.get("violations", [])
            hard_conflict = len(hard_violations) > 0
            print(f"  Hard制約    : {'違反あり' if hard_conflict else '問題なし'}")
            
            # Show CSV export value for comparison
            from evaluation.exporters.normalizer import _normalize_conflict_field
            crit_obj = _normalize_conflict_field(crit_raw)
            hard_pred_csv = bool(crit_obj.get("conflict"))
            print(f"    (CSV出力値: {hard_pred_csv}, hard_report.violations: {len(hard_violations)})")
            
            if hard_violations:
                # Extract rule IDs from violations
                violation_rules = []
                for v in hard_violations:
                    if isinstance(v, dict):
                        violation_rules.append(v.get("rule", str(v)))
                    else:
                        violation_rules.append(str(v))
                print(f"    違反項目  : {', '.join(violation_rules)}")
            
            # Soft constraints - use soft_report
            soft_report = constraint_report.get("soft_report", {})
            soft_violations = soft_report.get("improvement_opportunities", [])
            soft_conflict = len(soft_violations) > 0
            print(f"  Soft制約    : {'違反あり' if soft_conflict else '問題なし'}")
            if soft_violations:
                print(f"    改善機会  : {len(soft_violations)}件")
            
            # Consistency - use cons_report
            cons_report = constraint_report.get("cons_report", {})
            cons_violations = cons_report.get("inconsistencies", [])
            cons_conflict = len(cons_violations) > 0
            print(f"  整合性      : {'違反あり' if cons_conflict else '問題なし'}")
            if cons_violations:
                print(f"    不整合    : {len(cons_violations)}件")
        
        print("✅ 実行完了")

        # prepare export fields (keep compatible with existing csv exporter expectations)
        # user_intentはresultからも取得（v9互換）
        user_intent = result.get("user_intent") or user_req.get("UserIntent") or ""

        # predicted intentもresultから優先取得
        feval = result.get("final_evaluation") or {}
        parsed_obj = result.get("parsed")
        pred_intent = result.get("intent_pred") or feval.get("user_intent") or feval.get("intent")
        if not pred_intent and isinstance(parsed_obj, dict):
            pred_intent = parsed_obj.get("intent")

        # adjustments
        adjustment_requests = []
        if isinstance(feval, dict):
            integrated_obj = feval.get("integrated") or feval.get("integration")
            if isinstance(integrated_obj, dict):
                adj = integrated_obj.get("final_proposal") or integrated_obj.get("proposal")
                if adj:
                    adjustment_requests = [adj] if not isinstance(adj, list) else adj
        if not adjustment_requests:
            top_adj = result.get("adjustment_requests") or result.get("adjustments") or result.get("final_proposal")
            if top_adj:
                adjustment_requests = [top_adj] if not isinstance(top_adj, list) else top_adj

        adjustment_generated = bool(adjustment_requests)

        gold_labels = load_yaml(sdir / "gold.yaml") or load_yaml(sdir / "gold_labels.yaml") or {}

        result_for_export = dict(result)
        result_for_export["user_intent"] = user_intent
        result_for_export["pred_intent"] = pred_intent
        result_for_export["adjustment_requests"] = adjustment_requests
        result_for_export["adjustment_generated"] = adjustment_generated

        # copy some nested fields if present
        feval = result.get("final_evaluation") or {}
        crit_raw = result.get("critical_conflict") or result.get("critical_conflict_result") or feval.get("critical_conflict") or feval.get("critical_conflict_result")
        flex_raw = result.get("flexible_conflict_result") or result.get("flexible_conflict") or feval.get("flexible_conflict_result") or feval.get("flexible_conflict")
        cons_raw = result.get("consistency_result") or result.get("consistency") or feval.get("consistency_result") or feval.get("consistency")
        if crit_raw is not None:
            result_for_export["critical_conflict"] = crit_raw
        if flex_raw is not None:
            result_for_export["flexible_conflict"] = flex_raw
        if cons_raw is not None:
            result_for_export["consistency_result"] = cons_raw

        if gold_labels:
            for k in ("gold_critical", "gold_flexible", "gold_adjustment_needed"):
                if k in gold_labels:
                    result_for_export[k] = gold_labels[k]

        # Write to scenarios/{scenario_id}/results.csv
        scenarios_dir = output_base / "scenarios" / sdir.name
        scenarios_dir.mkdir(parents=True, exist_ok=True)
        append_run_result(str(scenarios_dir), scenario_id=sdir.name, step_idx=idx, user_command=cmd, env=env, states=states, result=result_for_export)


def _read_latest_results_row(output_base: Path, scenario_id: str):
    path = output_base / "scenarios" / scenario_id / "results.csv"
    if not path.exists():
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            reader = list(csv.DictReader(f))
            if not reader:
                return None
            # return last row
            return reader[-1]
    except Exception:
        return None


def write_combined_results(targets, out_file: Path, output_base: Path):
    out_file.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for sid in targets:
        row = _read_latest_results_row(output_base, sid)
        if row is None:
            empty = {k: "" for k in DEFAULT_FIELDS}
            empty["scenario_id"] = sid
            rows.append(empty)
        else:
            normalized = {k: (row.get(k) if k in row else "") for k in DEFAULT_FIELDS}
            if not normalized.get("scenario_id"):
                normalized["scenario_id"] = sid
            rows.append(normalized)

    with open(out_file, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=DEFAULT_FIELDS)
        writer.writeheader()
        for r in rows:
            writer.writerow(r)


def aggregate_and_export(output_base: Path):
    output_base.mkdir(parents=True, exist_ok=True)
    aggregate_metrics(str(output_base))
    write_excel_from_csvs(str(output_base))


def get_targets_from_args(args, scenarios_root: Path = SCENARIOS_ROOT):
    """Return list of scenario ids based on args which may provide scenarios, range, group-file, scenario."""
    def normalize_id(sid: str) -> str:
        return sid.strip().lower()

    targets = []
    if getattr(args, "scenarios", None):
        parts = [normalize_id(p) for p in args.scenarios.split(",") if p.strip()]
        targets = parts
    elif getattr(args, "range", None):
        try:
            a, b = args.range.split("-")
            a_id = normalize_id(a)
            b_id = normalize_id(b)
            import re
            ma = re.search(r"(\D*)(\d+)$", a_id)
            mb = re.search(r"(\D*)(\d+)$", b_id)
            if ma and mb and ma.group(1) == mb.group(1):
                prefix = ma.group(1)
                start = int(ma.group(2))
                end = int(mb.group(2))
                if start <= end:
                    width = len(ma.group(2))
                    targets = [f"{prefix}{str(i).zfill(width)}" for i in range(start, end + 1)]
        except Exception:
            raise
    elif getattr(args, "group_file", None):
        gpath = Path(args.group_file)
        if not gpath.exists():
            raise FileNotFoundError(args.group_file)
        data = load_yaml(gpath)
        if isinstance(data, list):
            targets = [normalize_id(x) for x in data if isinstance(x, str)]
        elif isinstance(data, dict):
            if "scenarios" in data and isinstance(data["scenarios"], list):
                targets = [normalize_id(x) for x in data["scenarios"] if isinstance(x, str)]
            else:
                for k, v in data.items():
                    if isinstance(v, list):
                        for item in v:
                            if isinstance(item, str):
                                targets.append(normalize_id(item))
        targets = list(dict.fromkeys(targets))
    elif getattr(args, "scenario", None):
        targets = [normalize_id(args.scenario)]
    else:
        if not scenarios_root.exists():
            raise FileNotFoundError(scenarios_root)
        targets = [p.name for p in sorted(scenarios_root.iterdir()) if p.is_dir()]

    return targets
