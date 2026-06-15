#!/usr/bin/env python3
"""
Run a subset of scenarios for quick validation.

Thin CLI wrapper that delegates actual execution to `evaluation.core.runner_core`.

Note: For the full, canonical experiment flow (run scenarios -> combined CSV -> metrics),
use `evaluation/cli/run_evaluate.py` which orchestrates scenario runs and metrics generation.
"""
import sys
import argparse
import yaml
from pathlib import Path

# Ensure project root is on sys.path so `from src...` imports work when
# running this script from a subdirectory inside `evaluation/`.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from evaluation.core import runner_core as rc

SCENARIOS_ROOT = PROJECT_ROOT / "evaluation" / "evaluation_scenarios" / "auto_scenarios_sets"


def load_yaml(path: Path):
    if not path.exists():
        return None
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def run_scenario_dir(sdir: Path, prompt_module_flexible=None, prompt_module_conflict=None, outdir: Path = None):
    out_base = outdir or (PROJECT_ROOT / "evaluation" / "outputs")
    return rc.run_scenario_dir(sdir, out_base, prompt_module_flexible=prompt_module_flexible, prompt_module_conflict=prompt_module_conflict)


def main():
    parser = argparse.ArgumentParser(description="Run subset of user_request.yaml scenarios")
    parser.add_argument("--limit", type=int, help="Run first N scenarios (sorted)")
    parser.add_argument("--ids", help="Comma-separated scenario ids to run, e.g. s001,s005")
    parser.add_argument("--pattern", help="Glob pattern to match scenario dirs, e.g. s00*")
    parser.add_argument("--category", help="Filter by category name (matches ViolationTypes, IntentCategory, DifficultyLevel, TimeBand)")
    parser.add_argument("--prompt-flex", help="Prompt module for flexible mode", default=None)
    parser.add_argument("--prompt-con", help="Prompt module for conflict mode", default=None)
    parser.add_argument("--outdir", help="Optional output base directory (defaults to evaluation/outputs)")

    args = parser.parse_args()

    if not SCENARIOS_ROOT.exists():
        print(f"シナリオルートが見つかりません: {SCENARIOS_ROOT}")
        return

    dirs = [p for p in sorted(SCENARIOS_ROOT.iterdir()) if p.is_dir()]

    # If category filter requested, load scenario index and precompute matching ids
    matching_ids = None
    if args.category:
        # Prefer generated index under evaluation/outputs but fall back to legacy analysis_outputs
        idx_path = PROJECT_ROOT / "evaluation" / "outputs" / "auto_scenarios_sets" / "scenario_index.yaml"
        legacy_idx = PROJECT_ROOT / "evaluation" / "analysis_outputs" / "auto_scenarios_sets" / "scenario_index.yaml"
        if not idx_path.exists() and legacy_idx.exists():
            idx_path = legacy_idx

        if idx_path.exists():
            try:
                with open(idx_path, "r", encoding="utf-8") as f:
                    idx = yaml.safe_load(f)
                    scenarios_meta = idx.get("Scenarios", {}) if isinstance(idx, dict) else {}
            except Exception:
                scenarios_meta = {}
        else:
            scenarios_meta = {}

        cat = args.category.strip().lower()
        matching_ids = set()
        for sid, meta in (scenarios_meta.items() if isinstance(scenarios_meta, dict) else []):
            if not isinstance(meta, dict):
                continue
            vtypes = meta.get("ViolationTypes") or []
            if any(str(v).strip().lower() == cat for v in (vtypes if isinstance(vtypes, list) else [vtypes])):
                matching_ids.add(sid.lower())
                continue
            if str(meta.get("IntentCategory", "")).strip().lower() == cat:
                matching_ids.add(sid.lower())
                continue
            if str(meta.get("DifficultyLevel", "")).strip().lower() == cat:
                matching_ids.add(sid.lower())
                continue
            if str(meta.get("TimeBand", "")).strip().lower() == cat:
                matching_ids.add(sid.lower())
                continue

        if not matching_ids:
            print(f"カテゴリ '{args.category}' に一致するシナリオが見つかりませんでした。条件を確認してください。")
            return

    selected = []
    if args.ids:
        ids = [s.strip().lower() for s in args.ids.split(",") if s.strip()]
        for d in dirs:
            if d.name.lower() in ids:
                selected.append(d)
    elif args.category:
        for d in dirs:
            if matching_ids and d.name.lower() in matching_ids:
                selected.append(d)
    elif args.pattern:
        import fnmatch
        for d in dirs:
            if fnmatch.fnmatch(d.name, args.pattern):
                selected.append(d)
    elif args.limit:
        selected = dirs[: args.limit]
    else:
        selected = dirs[:5]

    if not selected:
        print("実行するシナリオが見つかりません。条件を確認してください。")
        return

    if args.limit:
        selected = selected[: args.limit]

    for sdir in selected:
        run_scenario_dir(sdir, prompt_module_flexible=args.prompt_flex, prompt_module_conflict=args.prompt_con, outdir=(Path(args.outdir) if args.outdir else None))


if __name__ == "__main__":
    main()
