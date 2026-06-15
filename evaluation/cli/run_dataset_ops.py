#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from pathlib import Path

# allow running via path without installing package
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evaluation.dataset_ops import split_all, normalize_results_csvs, normalize_yaml_quotes


def main():
    ap = argparse.ArgumentParser(prog="run_dataset_ops", description="Dataset operations: split scenarios and normalize outputs")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sp_split = sub.add_parser("split", help="Split dataset YAMLs into per-scenario folders")
    sp_split.add_argument("--datasets-root", default="datasets/auto_scenarios_sets")
    sp_split.add_argument("--scenarios-root", default="evaluation_scenarios/auto_scenarios_sets")
    sp_split.add_argument("--hard", default="datasets/auto_scenarios_sets/_meta/rules/hard.yaml")
    sp_split.add_argument("--soft", default="datasets/auto_scenarios_sets/_meta/rules/soft.yaml")
    sp_split.add_argument("--consis", default="datasets/auto_scenarios_sets/_meta/rules/consis.yaml")

    sp_norm = sub.add_parser("normalize-csvs", help="Normalize results.csv files under outputs/")
    sp_norm.add_argument("--root", default=None, help="Outputs root (defaults to outputs/ or analysis_outputs/)")

    sp_q = sub.add_parser("normalize-quotes", help="Normalize YAML quotes under dataset root")
    sp_q.add_argument("--root", default="evaluation/datasets/auto_scenarios_sets", help="Dataset root to process")

    args = ap.parse_args()

    if args.cmd == "split":
        split_all(
            datasets_root=args.datasets_root,
            scenarios_root=args.scenarios_root,
            hard_rules_path=args.hard,
            soft_rules_path=args.soft,
            consis_rules_path=args.consis,
        )
    elif args.cmd == "normalize-csvs":
        n = normalize_results_csvs(args.root)
        print(f"Normalized {n} file(s)")
    elif args.cmd == "normalize-quotes":
        n = normalize_yaml_quotes(args.root)
        print(f"Quote-normalized {n} file(s)")


if __name__ == "__main__":
    main()
