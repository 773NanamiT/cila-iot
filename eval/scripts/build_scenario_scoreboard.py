#!/usr/bin/env python3
"""Build scenario-level score overview from run outputs.

Inputs:
- run_summary.csv
- manual_labeling/*_llm.csv (optional)

Output:
- scenario_scoreboard.csv
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from typing import Any


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists() or path.stat().st_size == 0:
        return []
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _to_float(v: Any) -> float:
    try:
        return float(v)
    except Exception:
        return 0.0


def _to_int(v: Any) -> int:
    try:
        return int(float(v))
    except Exception:
        return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Build scenario-level score overview CSV")
    parser.add_argument("--run-dir", required=True, help="Path to eval logs run directory")
    parser.add_argument(
        "--output",
        default="scenario_scoreboard.csv",
        help="Output filename under run-dir (default: scenario_scoreboard.csv)",
    )
    args = parser.parse_args()

    run_dir = Path(args.run_dir).resolve()
    if not run_dir.exists():
        raise SystemExit(f"run-dir not found: {run_dir}")

    run_summary = _read_csv(run_dir / "run_summary.csv")
    if not run_summary:
        raise SystemExit(f"run_summary.csv not found or empty: {run_dir / 'run_summary.csv'}")

    manual_dir = run_dir / "manual_labeling"
    cons_llm = _read_csv(manual_dir / "error_analysis_consistency_review_llm.csv")
    hs_llm = _read_csv(manual_dir / "error_analysis_hard_soft_review_llm.csv")
    multi_llm = _read_csv(manual_dir / "multi_constraint_review_llm.csv")

    cons_by_case: dict[str, dict[str, str]] = {}
    for r in cons_llm:
        case = r.get("case_id", "")
        if case:
            cons_by_case[case] = r

    hs_by_case_type: dict[tuple[str, str], dict[str, str]] = {}
    for r in hs_llm:
        case = r.get("case_id", "")
        ctype = (r.get("constraint_type", "") or "").lower()
        if case and ctype:
            hs_by_case_type[(case, ctype)] = r

    multi_by_case: dict[str, dict[str, str]] = {}
    for r in multi_llm:
        case = r.get("case_id", "")
        if case:
            multi_by_case[case] = r

    out_rows: list[dict[str, Any]] = []
    for r in run_summary:
        scenario = r.get("scenario", "")
        hard_match = int(r.get("pred_hard") == r.get("gold_hard"))
        soft_match = int(r.get("pred_soft") == r.get("gold_soft"))
        cons_match = int(r.get("pred_cons") == r.get("gold_cons"))
        base_score_3 = hard_match + soft_match + cons_match

        cons_r = cons_by_case.get(scenario, {})
        hs_hard = hs_by_case_type.get((scenario, "hard"), {})
        hs_soft = hs_by_case_type.get((scenario, "soft"), {})
        multi_r = multi_by_case.get(scenario, {})

        llm_cons_total = _to_float(cons_r.get("llm_total", ""))
        llm_cons_conf = _to_float(cons_r.get("llm_confidence", ""))

        llm_hard_total = _to_float(hs_hard.get("llm_total", ""))
        llm_soft_total = _to_float(hs_soft.get("llm_total", ""))
        llm_hs_total = llm_hard_total + llm_soft_total

        llm_multi_total = _to_float(multi_r.get("llm_total", ""))

        out_rows.append(
            {
                "scenario": scenario,
                "scenario_name": r.get("scenario_name", ""),
                "scenario_type": r.get("scenario_type", ""),
                "decision": r.get("decision", ""),
                "hard_match": hard_match,
                "soft_match": soft_match,
                "cons_match": cons_match,
                "base_score_3": base_score_3,
                "execution_time_ms": _to_float(r.get("execution_time_ms", 0)),
                "llm_total_tokens": _to_int(r.get("llm_total_tokens", 0)),
                "llm_call_count": _to_int(r.get("llm_call_count", 0)),
                "llm_cons_total": llm_cons_total,
                "llm_cons_confidence": llm_cons_conf,
                "llm_hard_total": llm_hard_total,
                "llm_soft_total": llm_soft_total,
                "llm_hard_soft_total": llm_hs_total,
                "llm_multi_total": llm_multi_total,
                "llm_cons_bucket": cons_r.get("llm_error_bucket", ""),
                "llm_cons_sub_error": cons_r.get("llm_sub_error", ""),
                "llm_hard_bucket": hs_hard.get("llm_error_bucket", ""),
                "llm_hard_sub_error": hs_hard.get("llm_sub_error", ""),
                "llm_soft_bucket": hs_soft.get("llm_error_bucket", ""),
                "llm_soft_sub_error": hs_soft.get("llm_sub_error", ""),
                "llm_multi_bucket": multi_r.get("llm_error_bucket", ""),
                "llm_multi_sub_error": multi_r.get("llm_sub_error", ""),
            }
        )

    output_path = run_dir / args.output
    fieldnames = list(out_rows[0].keys())

    with output_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(out_rows[0].keys()))
        writer.writeheader()
        writer.writerows(out_rows)

    # Sorted variants for quick inspection
    sorted_desc_path = run_dir / "scenario_scoreboard_sorted_by_score_desc.csv"
    sorted_asc_path = run_dir / "scenario_scoreboard_sorted_by_score_asc.csv"

    rows_desc = sorted(
        out_rows,
        key=lambda x: (
            _to_int(x.get("base_score_3", 0)),
            _to_float(x.get("llm_hard_soft_total", 0)) + _to_float(x.get("llm_cons_total", 0)) + _to_float(x.get("llm_multi_total", 0)),
        ),
        reverse=True,
    )
    rows_asc = list(reversed(rows_desc))

    with sorted_desc_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows_desc)

    with sorted_asc_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows_asc)

    # Failure-focused extract
    failure_rows = [
        r for r in out_rows
        if _to_int(r.get("base_score_3", 0)) < 3
        or _to_int(r.get("hard_match", 0)) == 0
        or _to_int(r.get("soft_match", 0)) == 0
        or _to_int(r.get("cons_match", 0)) == 0
    ]
    failure_path = run_dir / "scenario_scoreboard_failures.csv"
    with failure_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(failure_rows)

    avg_base = sum(_to_int(x["base_score_3"]) for x in out_rows) / len(out_rows)
    print(f"Wrote: {output_path}")
    print(f"Wrote: {sorted_desc_path}")
    print(f"Wrote: {sorted_asc_path}")
    print(f"Wrote: {failure_path}")
    print(f"Scenarios: {len(out_rows)} | Avg base_score_3: {avg_base:.3f}")
    print(f"Failure rows: {len(failure_rows)}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
