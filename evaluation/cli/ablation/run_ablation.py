#!/usr/bin/env python3
"""
Ablation evaluation runner.

Compares four backend configurations for constraint inference:
A: hard=LLM, soft+cons=LLM
B: hard=SRC, soft+cons=LLM
C: hard=LLM, soft+cons=SRC
D: hard=SRC, soft+cons=SRC
"""
import argparse
import sys
import os
from pathlib import Path
from datetime import datetime
import csv

# Ensure evaluation context for prompt loader
os.environ["CILA_USE_EVALUATION_PROMPTS"] = "1"

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from evaluation.core import runner_core as rc
from evaluation.cli.ablation.backends import (
    BACKEND_CONDITIONS,
    resolve_prompts,
    set_hard_backend,
    set_soft_backend,
    set_cons_backend,
    condition_label,
)
from evaluation.tools.generators.resolution_template import generate_evaluation_file as generate_resolution_eval
from evaluation.tools.generators.intent_template import generate_evaluation_file as generate_intent_eval


def generate_condition_comparisons(base_dir: Path, conditions: list):
    """
    各条件（A, B, C, D）の detection メトリクスを読み込み、制約タイプ別の比較CSVを生成
    
    生成されるファイル:
    - comparison_hard.csv
    - comparison_soft.csv
    - comparison_cons.csv
    """
    from datetime import datetime
    comparison_dir = base_dir / "_comparison"
    comparison_dir.mkdir(exist_ok=True)
    constraint_types = ["hard", "soft", "cons"]
    for ctype in constraint_types:
        comparison_data = []
        for condition in conditions:
            hb, sb = BACKEND_CONDITIONS[condition]
            cond_dir = base_dir / condition_label(hb, sb, condition)
            detection_file = cond_dir / "detection" / f"{ctype}.csv"
            if not detection_file.exists():
                print(f"⚠️  Condition {condition}: {ctype}.csv not found")
                continue
            with open(detection_file, encoding="utf-8") as f:
                reader = csv.DictReader(f)
                row = next(reader, None)
                if row:
                    row["condition"] = condition
                    comparison_data.append(row)
        if comparison_data:
            comparison_csv = comparison_dir / f"{ctype}.csv"
            with open(comparison_csv, "w", encoding="utf-8", newline="") as f:
                fieldnames = ["condition"] + [k for k in comparison_data[0].keys() if k != "condition"]
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(comparison_data)
            print(f"✓ {comparison_csv.name}")
        else:
            print(f"⚠️  No data for {ctype}.csv")


def generate_violation_count_comparisons(base_dir: Path, conditions: list):
    """
    各条件（A, B, C, D）の constraint_accuracy by_violation_count メトリクスを読み込み、
    違反数別の比較CSVを生成
    
    生成されるファイル:
    - comparison_violation_count_0.csv（違反なし）
    - comparison_violation_count_1.csv（単一違反）
    - comparison_violation_count_2.csv（複数違反の一部）
    - comparison_violation_count_3.csv（全て違反）
    """
    from datetime import datetime
    comparison_dir = base_dir / "_comparison"
    comparison_dir.mkdir(exist_ok=True)
    violation_counts = ["0", "1", "2", "3"]
    for vcount in violation_counts:
        comparison_data = []
        for condition in conditions:
            hb, sb = BACKEND_CONDITIONS[condition]
            cond_dir = base_dir / condition_label(hb, sb, condition)
            violation_file = cond_dir / "constraint_accuracy" / "by_violation_count" / f"{vcount}.csv"
            if not violation_file.exists():
                continue
            with open(violation_file, encoding="utf-8") as f:
                reader = csv.DictReader(f)
                row = next(reader, None)
                if row:
                    row["condition"] = condition
                    comparison_data.append(row)
        if comparison_data:
            comparison_csv = comparison_dir / f"violation_count_{vcount}.csv"
            with open(comparison_csv, "w", encoding="utf-8", newline="") as f:
                fieldnames = ["condition"] + [k for k in comparison_data[0].keys() if k != "condition"]
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(comparison_data)
            print(f"✓ {comparison_csv.name}")
        else:
            print(f"⚠️  No data for violation_count_{vcount}.csv")


def generate_constraint_accuracy_comparison(base_dir: Path, conditions: list):
    """
    各条件の constraint_accuracy.csv をまとめた比較CSVを生成

    生成されるファイル:
    - comparison_constraint_accuracy.csv
    
    注: 現行形式は Accuracy = (TP + TN)/(TP + TN + FP + FN) を出力
    """
    rows = []

    for condition in conditions:
        hb, sb = BACKEND_CONDITIONS[condition]
        cond_dir = base_dir / condition_label(hb, sb, condition)
        acc_file = cond_dir / "constraint_accuracy" / "constraint_accuracy.csv"

        if not acc_file.exists():
            print(f"⚠️  Condition {condition}: constraint_accuracy.csv not found")
            continue

        with open(acc_file, encoding="utf-8") as f:
            reader = csv.DictReader(f)
            row = next(reader, None)
            if row:
                row["condition"] = condition
                rows.append(row)

    from datetime import datetime
    comparison_dir = base_dir / "_comparison"
    comparison_dir.mkdir(exist_ok=True)
    if rows:
        out_csv = comparison_dir / "constraint_accuracy.csv"
        with open(out_csv, "w", encoding="utf-8", newline="") as f:
            # Ensure fieldnames are in consistent order
            fieldnames = [
                "condition",
                "accuracy_tp",
                "accuracy_fn",
                "accuracy",
            ]
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')
            writer.writeheader()
            writer.writerows(rows)
        print(f"✓ {out_csv.name}")
    else:
        print("⚠️  No data for constraint_accuracy.csv")


def create_output_structure():
    now = datetime.now()
    date_part = now.strftime("%Y%m%d")
    time_part = now.strftime("%H%M%S")
    base = PROJECT_ROOT / "evaluation" / "results" / "ablation_evaluation" / date_part / time_part
    base.mkdir(parents=True, exist_ok=True)
    return base


def run_condition(targets, out_base: Path, hard_soft_backend: str, cons_backend: str, condition: str = None):
    # Set hard/soft backend flag
    set_hard_backend(hard_soft_backend)
    set_soft_backend(hard_soft_backend)
    set_cons_backend(cons_backend)

    # Consistency prompt module is selected separately from the backend flag.
    os.environ["CILA_CONS_PROMPT_MODULE"] = resolve_prompts(cons_backend)

    # Resolve prompt module for consistency only
    prompt_con = resolve_prompts(cons_backend)
    prompt_flex = None  # Not used, softはdetector.pyで自動切替

    cond_dir = out_base / condition_label(hard_soft_backend, cons_backend, condition)
    cond_dir.mkdir(parents=True, exist_ok=True)
    
    scenario_count = 0
    error_count = 0

    # Run scenarios
    import contextlib
    for sid in targets:
        sdir = rc.SCENARIOS_ROOT / sid
        if not sdir.exists():
            sdir = sdir.with_name(sid.upper())
        if not sdir.exists():
            print(f"⚠️  Scenario not found, skipping: {sid}")
            error_count += 1
            continue

        # CWDをシナリオディレクトリに一時的に変更
        prev_cwd = os.getcwd()
        try:
            os.chdir(sdir)
            print(f"  [{datetime.now().strftime('%H:%M:%S')}] {sid}...", end=" ", flush=True)
            rc.run_scenario_dir(sdir, cond_dir, prompt_module_flexible=prompt_flex, prompt_module_conflict=prompt_con)
            print("✓")
            scenario_count += 1
        except Exception as e:
            print(f"✗ {e}")
            error_count += 1
        finally:
            os.chdir(prev_cwd)
    
    print(f"\n  Completed: {scenario_count}/{len(targets)}")
    if error_count > 0:
        print(f"  Errors: {error_count}")

    # Write combined CSV
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Generating combined results...", end=" ", flush=True)
    rng = f"{targets[0]}-{targets[-1]}" if len(targets) > 1 else targets[0]
    combined_path = cond_dir / f"combined_results_{rng}.csv"
    try:
        rc.write_combined_results(targets, combined_path, cond_dir)
        print("✓")
    except Exception as e:
        print(f"✗ {e}")
        return
    
    # Generate metrics (detection CSVs)
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Computing metrics...", end=" ", flush=True)
    try:
        from evaluation.metrics.generation import generate_all_metrics
        generate_all_metrics(combined_path, cond_dir)
        print("✓")
    except Exception as e:
        print(f"⚠️  {e}")
    
    # Generate adjustment resolution evaluation template
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Preparing adjustment evaluation file...", end=" ", flush=True)
    try:
        generate_resolution_eval(run_dir=str(cond_dir))
        print("✓")
    except Exception as e:
        print(f"⚠️  {e}")
    
    # Generate intent preservation evaluation template
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Preparing intent preservation evaluation file...", end=" ", flush=True)
    try:
        generate_intent_eval(run_dir=str(cond_dir))
        print("✓")
    except Exception as e:
        print(f"⚠️  {e}")


def main():
    p = argparse.ArgumentParser(description="Run ablation evaluation across backend configurations")
    p.add_argument("--range", help="Range like s001-s006")
    p.add_argument("--scenario", help="Single scenario id")
    p.add_argument("--scenarios", help="Comma-separated scenario ids")
    p.add_argument("--conditions", help="Subset of conditions e.g. A,B,C,D")
    args = p.parse_args()

    try:
        targets = rc.get_targets_from_args(args, rc.SCENARIOS_ROOT)
    except Exception as e:
        print(f"Invalid target specification: {e}")
        return 1
    if not targets:
        print("No targets found.")
        return 1

    out_base = create_output_structure()

    selected = list(BACKEND_CONDITIONS.keys())
    if args.conditions:
        selected = [c.strip().upper() for c in args.conditions.split(",") if c.strip()]
        for c in selected:
            if c not in BACKEND_CONDITIONS:
                print(f"Unknown condition: {c}")
                return 1

    for cond in selected:
        hb, cb = BACKEND_CONDITIONS[cond]
        print(f"\n=== Running condition {cond}: hard+soft={hb}, cons={cb} ===")
        run_condition(targets, out_base, hb, cb, cond)

    # Generate comparison CSVs across all conditions
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Generating comparison CSVs...", end=" ", flush=True)
    try:
        generate_condition_comparisons(out_base, selected)
        generate_constraint_accuracy_comparison(out_base, selected)
        generate_violation_count_comparisons(out_base, selected)
        print("")
    except Exception as e:
        print(f"\n⚠️  Comparison CSV generation: {e}")

    print(f"\nAll conditions completed. Results under: {out_base}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
