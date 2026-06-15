#!/usr/bin/env python3
"""Build a report bundle from eval run outputs.

This script reads run artifacts produced by run_eval_with_detailed_logs.py and
creates a report bundle under eval/reports/run_<run_name>/.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    if not path.exists() or path.stat().st_size == 0:
        return []
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def read_json(path: Path) -> dict[str, Any]:
    if not path.exists() or path.stat().st_size == 0:
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def to_int(value: Any) -> int:
    try:
        return int(float(value))
    except Exception:
        return 0


def to_float(value: Any) -> float:
    try:
        return float(value)
    except Exception:
        return 0.0


def mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def pct(numerator: float, denominator: float) -> float:
    return (numerator / denominator * 100.0) if denominator else 0.0


def rubric_total_from_row(row: dict[str, Any], keys: list[str], max_total: float) -> float:
    """Recompute rubric total from per-item columns and clamp to valid range."""
    total = sum(to_float(row.get(k, 0.0)) for k in keys)
    if total < 0:
        return 0.0
    if total > max_total:
        return max_total
    return total


def top_counter_items(counter: Counter[str], top_n: int = 5) -> list[tuple[str, int]]:
    return [(k, int(v)) for k, v in counter.most_common(top_n)]


def compute_base_rows(run_summary_rows: list[dict[str, str]], scoreboard_rows: list[dict[str, str]]) -> list[dict[str, Any]]:
    if scoreboard_rows:
        return [
            {
                "scenario": r.get("scenario", ""),
                "scenario_name": r.get("scenario_name", ""),
                "scenario_type": r.get("scenario_type", ""),
                "decision": r.get("decision", ""),
                "hard_match": to_int(r.get("hard_match", 0)),
                "soft_match": to_int(r.get("soft_match", 0)),
                "cons_match": to_int(r.get("cons_match", 0)),
                "base_score_3": to_int(r.get("base_score_3", 0)),
                "execution_time_ms": to_float(r.get("execution_time_ms", 0.0)),
            }
            for r in scoreboard_rows
        ]

    rows: list[dict[str, Any]] = []
    for r in run_summary_rows:
        hard_match = int(to_int(r.get("pred_hard", 0)) == to_int(r.get("gold_hard", 0)))
        soft_match = int(to_int(r.get("pred_soft", 0)) == to_int(r.get("gold_soft", 0)))
        cons_match = int(to_int(r.get("pred_cons", 0)) == to_int(r.get("gold_cons", 0)))
        rows.append(
            {
                "scenario": r.get("scenario", ""),
                "scenario_name": r.get("scenario_name", ""),
                "scenario_type": r.get("scenario_type", ""),
                "decision": r.get("decision", ""),
                "hard_match": hard_match,
                "soft_match": soft_match,
                "cons_match": cons_match,
                "base_score_3": hard_match + soft_match + cons_match,
                "execution_time_ms": to_float(r.get("execution_time_ms", 0.0)),
            }
        )
    return rows


def build_summary(run_dir: Path) -> dict[str, Any]:
    run_summary_rows = read_csv_rows(run_dir / "run_summary.csv")
    if not run_summary_rows:
        raise SystemExit(f"run_summary.csv not found or empty: {run_dir / 'run_summary.csv'}")

    metrics = read_json(run_dir / "metrics.json")
    scoreboard_rows = read_csv_rows(run_dir / "scenario_scoreboard.csv")
    base_rows = compute_base_rows(run_summary_rows, scoreboard_rows)

    total = len(base_rows)
    score_counter = Counter(r["base_score_3"] for r in base_rows)

    hard_match_count = sum(r["hard_match"] for r in base_rows)
    soft_match_count = sum(r["soft_match"] for r in base_rows)
    cons_match_count = sum(r["cons_match"] for r in base_rows)

    decision_counter = Counter((r.get("decision") or "UNKNOWN").upper() for r in base_rows)

    execution_times = [r["execution_time_ms"] for r in base_rows]
    avg_exec_time = mean(execution_times)
    token_usage = metrics.get("token_usage", {}) if isinstance(metrics, dict) else {}

    bucket_counter = Counter()
    if scoreboard_rows:
        for r in scoreboard_rows:
            for key in ("llm_cons_bucket", "llm_hard_bucket", "llm_soft_bucket", "llm_multi_bucket"):
                bucket = (r.get(key) or "").strip()
                if bucket:
                    prefix = key.replace("llm_", "").replace("_bucket", "")
                    bucket_counter[f"{prefix}:{bucket}".lower()] += 1

    cons_llm_rows = read_csv_rows(run_dir / "manual_labeling" / "error_analysis_consistency_review_llm.csv")
    hs_llm_rows = read_csv_rows(run_dir / "manual_labeling" / "error_analysis_hard_soft_review_llm.csv")
    multi_llm_rows = read_csv_rows(run_dir / "manual_labeling" / "multi_constraint_review_llm.csv")

    hard_llm_rows = [r for r in hs_llm_rows if (r.get("constraint_type") or "").lower() == "hard"]
    soft_llm_rows = [r for r in hs_llm_rows if (r.get("constraint_type") or "").lower() == "soft"]

    cons_sub_counter = Counter((r.get("llm_sub_error") or "").strip() for r in cons_llm_rows if (r.get("llm_sub_error") or "").strip())
    hard_sub_counter = Counter((r.get("llm_sub_error") or "").strip() for r in hard_llm_rows if (r.get("llm_sub_error") or "").strip())
    soft_sub_counter = Counter((r.get("llm_sub_error") or "").strip() for r in soft_llm_rows if (r.get("llm_sub_error") or "").strip())
    multi_sub_counter = Counter((r.get("llm_sub_error") or "").strip() for r in multi_llm_rows if (r.get("llm_sub_error") or "").strip())

    rooted_true = sum(1 for r in hs_llm_rows if str(r.get("llm_rooted_in_understanding", "")).strip().lower() == "true")

    cons_totals = [rubric_total_from_row(r, ["llm_CR1", "llm_CR2", "llm_CR3", "llm_CR4"], 12.0) for r in cons_llm_rows]
    hard_totals = [rubric_total_from_row(r, ["llm_UR1", "llm_UR2", "llm_UR3", "llm_UR4", "llm_UR5"], 10.0) for r in hard_llm_rows]
    soft_totals = [rubric_total_from_row(r, ["llm_UR1", "llm_UR2", "llm_UR3", "llm_UR4", "llm_UR5"], 10.0) for r in soft_llm_rows]
    multi_totals = [rubric_total_from_row(r, ["llm_MR1", "llm_MR2", "llm_MR3", "llm_MR4"], 12.0) for r in multi_llm_rows]

    total_bucket = sum(bucket_counter.values()) or 1

    match_counts = {
        "hard": hard_match_count,
        "soft": soft_match_count,
        "consistency": cons_match_count,
    }
    mismatch_counts = {
        "hard": total - hard_match_count,
        "soft": total - soft_match_count,
        "consistency": total - cons_match_count,
    }

    # Data-driven observations (no LLM).
    observations: list[str] = []
    if total > 0:
        weakest_axis = min(match_counts.items(), key=lambda x: x[1])[0]
        observations.append(f"最も一致率が低い軸は {weakest_axis} で、不一致は {mismatch_counts[weakest_axis]}/{total} 件。")

        perfect_count = score_counter.get(3, 0)
        observations.append(f"完全一致(3/3)は {perfect_count}/{total} 件、非完全一致は {total - perfect_count} 件。")

        top_decision, top_decision_count = max(decision_counter.items(), key=lambda x: x[1])
        observations.append(f"判定分布では {top_decision} が最多で {top_decision_count}/{total} 件。")
        if token_usage:
            observations.append(
                f"平均トークン数（1シナリオ）は {to_float(token_usage.get('avg_total_tokens_per_scenario', 0.0)):.1f} tokens。"
            )

    if cons_sub_counter:
        sub, cnt = cons_sub_counter.most_common(1)[0]
        observations.append(f"Consistency の主要サブエラーは {sub} ({cnt} 件)。")
    if hard_sub_counter:
        sub, cnt = hard_sub_counter.most_common(1)[0]
        observations.append(f"Hard の主要サブエラーは {sub} ({cnt} 件)。")
    if soft_sub_counter:
        sub, cnt = soft_sub_counter.most_common(1)[0]
        observations.append(f"Soft の主要サブエラーは {sub} ({cnt} 件)。")

    failure_rows = read_csv_rows(run_dir / "scenario_scoreboard_failures.csv")
    top_failures = [
        {
            "scenario": r.get("scenario", ""),
            "scenario_name": r.get("scenario_name", ""),
            "scenario_type": r.get("scenario_type", ""),
            "decision": r.get("decision", ""),
            "base_score_3": to_int(r.get("base_score_3", 0)),
            "hard_match": to_int(r.get("hard_match", 0)),
            "soft_match": to_int(r.get("soft_match", 0)),
            "cons_match": to_int(r.get("cons_match", 0)),
        }
        for r in failure_rows[:10]
    ]

    return {
        "run_name": run_dir.name,
        "scenario_count": total,
        "generated_at": datetime.now().isoformat(),
        "source": {
            "run_dir": str(run_dir),
            "summary_csv": str(run_dir / "run_summary.csv"),
            "metrics_json": str(run_dir / "metrics.json"),
            "scenario_scoreboard_csv": str(run_dir / "scenario_scoreboard.csv"),
            "scenario_report_html": str(run_dir / "scenario_report.html"),
        },
        "base_score_3": {
            "perfect": score_counter.get(3, 0),
            "partial": score_counter.get(2, 0),
            "low": score_counter.get(1, 0) + score_counter.get(0, 0),
        },
        "match_rates": {
            "hard": pct(hard_match_count, total),
            "soft": pct(soft_match_count, total),
            "consistency": pct(cons_match_count, total),
        },
        "match_counts": match_counts,
        "mismatch_counts": mismatch_counts,
        "decision_distribution": {k: int(v) for k, v in decision_counter.items()},
        "execution_time_ms": {
            "average": avg_exec_time,
            "total": sum(execution_times),
        },
        "token_usage": token_usage,
        "llm_review_counts": {
            "consistency": len(cons_llm_rows),
            "hard": len(hard_llm_rows),
            "soft": len(soft_llm_rows),
            "multi": len(multi_llm_rows),
        },
        "llm_total_avg": {
            "consistency": mean(cons_totals),
            "hard": mean(hard_totals),
            "soft": mean(soft_totals),
            "multi": mean(multi_totals),
        },
        "llm_rooted_in_understanding": {
            "true_count": rooted_true,
            "total": len(hs_llm_rows),
            "rate_percent": pct(rooted_true, len(hs_llm_rows)) if hs_llm_rows else 0.0,
        },
        "error_bucket_share": {
            "consistency": round(bucket_counter.get("cons:c", 0) / total_bucket, 3),
            "hard": round(bucket_counter.get("hard:h", 0) / total_bucket, 3),
            "soft": round(bucket_counter.get("soft:s", 0) / total_bucket, 3),
            "multi": round(bucket_counter.get("multi:m", 0) / total_bucket, 3),
            "soft_c": round(bucket_counter.get("soft:c", 0) / total_bucket, 3),
        },
        "error_bucket_counts": {k: int(v) for k, v in bucket_counter.items()},
        "sub_error_top": {
            "consistency": top_counter_items(cons_sub_counter),
            "hard": top_counter_items(hard_sub_counter),
            "soft": top_counter_items(soft_sub_counter),
            "multi": top_counter_items(multi_sub_counter),
        },
        "top_failures": top_failures,
        "observations": observations,
        "metrics": metrics,
    }


def fmt_num(value: Any, digits: int = 3) -> str:
    if value is None:
        return "N/A"
    try:
        return f"{float(value):.{digits}f}"
    except Exception:
        return "N/A"


def build_readme(summary: dict[str, Any]) -> str:
    run_name = summary["run_name"]
    total = summary["scenario_count"]
    perfect = summary["base_score_3"]["perfect"]
    partial = summary["base_score_3"]["partial"]
    low = summary["base_score_3"]["low"]

    return f"""# {run_name} レポート

このフォルダには、eval/logs/{run_name}/ の結果を要約した資料をまとめています。

## 収録ファイル

- [RESULTS_AND_CONSIDERATIONS.md](RESULTS_AND_CONSIDERATIONS.md)
- [CRITERIA_RESULT_MAPPING.md](CRITERIA_RESULT_MAPPING.md)
- [summary.json](summary.json)
- [scenario_report.html](scenario_report.html)

## 参照元

- 実行結果一式: ../logs/{run_name}/
- スコア一覧: ../logs/{run_name}/scenario_scoreboard.csv

## 要旨

この run は {total} シナリオを対象に評価され、3/3 完全一致が {perfect} 件、2/3 が {partial} 件、0-1/3 が {low} 件でした。
"""


def build_results_and_considerations(summary: dict[str, Any]) -> str:
    total = summary["scenario_count"]
    perfect = summary["base_score_3"]["perfect"]
    partial = summary["base_score_3"]["partial"]
    low = summary["base_score_3"]["low"]

    match_rates = summary["match_rates"]
    match_counts = summary["match_counts"]
    decisions = summary["decision_distribution"]
    token_usage = summary.get("token_usage", {})
    observations = summary.get("observations", [])
    top_failures = summary.get("top_failures", [])

    obs_md = "\n".join(f"- {x}" for x in observations) if observations else "- 特徴的な傾向は抽出されませんでした。"

    failures_md = "\n".join(
        f"- {r.get('scenario')} ({r.get('scenario_name')}): score={r.get('base_score_3')} / H={r.get('hard_match')} S={r.get('soft_match')} C={r.get('cons_match')}"
        for r in top_failures[:5]
    ) if top_failures else "- 失敗ケースは記録されていません。"

    return f"""# {summary['run_name']} の結果と考察

## 1. 実行概要

- 対象シナリオ数: {total}
- 完全一致 (base_score_3 = 3): {perfect}
- 部分一致 (base_score_3 = 2): {partial}
- 低スコア (0-1/3): {low}
- 平均実行時間: {summary['execution_time_ms']['average'] / 1000:.2f} 秒 / シナリオ

## 2. 主要結果

### 2.1 ルール一致率

- Hard match: {fmt_num(match_rates.get('hard'))}% ({match_counts.get('hard', 0)} / {total})
- Soft match: {fmt_num(match_rates.get('soft'))}% ({match_counts.get('soft', 0)} / {total})
- Consistency match: {fmt_num(match_rates.get('consistency'))}% ({match_counts.get('consistency', 0)} / {total})

### 2.2 判定分布

- ACCEPT: {decisions.get('ACCEPT', 0)}
- REJECT: {decisions.get('REJECT', 0)}
- ADJUST: {decisions.get('ADJUST', 0)}

### 2.3 トークン使用量

- Prompt tokens: {token_usage.get('prompt_tokens', 0)}
- Completion tokens: {token_usage.get('completion_tokens', 0)}
- Total tokens: {token_usage.get('total_tokens', 0)}
- 平均 tokens / scenario: {fmt_num(token_usage.get('avg_total_tokens_per_scenario', 0), 2)}
- 平均 LLM calls / scenario: {fmt_num(token_usage.get('avg_llm_calls_per_scenario', 0), 2)}

## 3. データからの主要観察

{obs_md}

## 4. 低スコア側の代表ケース

{failures_md}

## 5. 参照元

- ../../logs/{summary['run_name']}/run_summary.csv
- ../../logs/{summary['run_name']}/metrics.json
- ../../logs/{summary['run_name']}/scenario_scoreboard.csv
- scenario_report.html
"""


def build_criteria_mapping(summary: dict[str, Any]) -> str:
    metrics = summary.get("metrics", {})
    hard_scores = metrics.get("hard", {}).get("scores", {})
    soft_scores = metrics.get("soft", {}).get("scores", {})
    cons_scores = metrics.get("cons", {}).get("scores", {})

    llm_counts = summary.get("llm_review_counts", {})
    llm_avg = summary.get("llm_total_avg", {})
    rooted = summary.get("llm_rooted_in_understanding", {})
    sub_top = summary.get("sub_error_top", {})

    cons_top = ", ".join([f"{k}:{v}" for k, v in sub_top.get("consistency", [])]) or "N/A"
    hard_top = ", ".join([f"{k}:{v}" for k, v in sub_top.get("hard", [])]) or "N/A"
    soft_top = ", ".join([f"{k}:{v}" for k, v in sub_top.get("soft", [])]) or "N/A"
    multi_top = ", ".join([f"{k}:{v}" for k, v in sub_top.get("multi", [])]) or "N/A"
    token_usage = summary.get("token_usage", {})

    return f"""# 評価基準と評価結果の対応表（{summary['run_name']}）

この文書は、eval/eval_package.doc の評価基準（項目）と、{summary['run_name']} の実測結果を対応付けて整理したものです。

## 1. 全体評価基準（既存メトリクス）への対応

| 評価基準 | 対応する結果項目 | 今回の結果 | 解釈 |
|---|---|---:|---|
| Hard 検出性能 | Precision / Recall / F1 | {fmt_num(hard_scores.get('precision'))} / {fmt_num(hard_scores.get('recall'))} / {fmt_num(hard_scores.get('f1'))} | Hard の見落とし傾向を把握 |
| Soft 検出性能 | Precision / Recall / F1 | {fmt_num(soft_scores.get('precision'))} / {fmt_num(soft_scores.get('recall'))} / {fmt_num(soft_scores.get('f1'))} | Soft の見落とし傾向を把握 |
| Consistency 検出性能 | Precision / Recall / F1 | {fmt_num(cons_scores.get('precision'))} / {fmt_num(cons_scores.get('recall'))} / {fmt_num(cons_scores.get('f1'))} | Consistency の誤検出傾向を把握 |
| シナリオ総合整合 | base_score_3 分布 | 3点:{summary['base_score_3']['perfect']}, 2点:{summary['base_score_3']['partial']}, 0-1点:{summary['base_score_3']['low']} | 完全一致と部分一致のバランスを確認 |

## 2. 追加 rubric（6.1 / 6.2 / 6.3）への対応

### 2.1 Consistency rubric（CR1-CR4）

| 評価基準 | 対応データ | 観測結果 |
|---|---|---|
| CR1-CR4 合計（最大12） | manual_labeling/error_analysis_consistency_review_llm.csv の llm_CR1-CR4 再計算合計 | 平均 {fmt_num(llm_avg.get('consistency'))}（n={llm_counts.get('consistency', 0)}） |
| C系内訳（集計） | llm_cons_sub_error | {cons_top} |

### 2.2 Understanding rubric（UR1-UR5）

| 評価基準 | 対応データ | 観測結果 |
|---|---|---|
| UR1-UR5 合計（最大10） | manual_labeling/error_analysis_hard_soft_review_llm.csv の llm_UR1-UR5 再計算合計 | Hard 平均 {fmt_num(llm_avg.get('hard'))}（n={llm_counts.get('hard', 0)}） / Soft 平均 {fmt_num(llm_avg.get('soft'))}（n={llm_counts.get('soft', 0)}） |
| Understanding 起因率 | llm_rooted_in_understanding | True 比率 {fmt_num(rooted.get('rate_percent'))}%（{rooted.get('true_count', 0)}/{rooted.get('total', 0)}） |
| Hard 側下位エラー | llm_hard_sub_error | {hard_top} |
| Soft 側下位エラー | llm_soft_sub_error | {soft_top} |

### 2.3 Multi-constraint rubric（MR1-MR4）

| 評価基準 | 対応データ | 観測結果 |
|---|---|---|
| MR1-MR4 合計（最大12） | manual_labeling/multi_constraint_review_llm.csv の llm_MR1-MR4 再計算合計 | 平均 {fmt_num(llm_avg.get('multi'))}（n={llm_counts.get('multi', 0)}） |
| Multi 下位エラー | llm_sub_error | {multi_top} |

## 3. 追加指標（7章）への対応

### 3.1 Consistency FP Breakdown

| 指標 | 結果 |
|---|---|
| Consistency FP 件数 | {metrics.get('cons', {}).get('confusion', {}).get('fp', 0)} |

### 3.2 Understanding-Linked FN Rate

| 指標 | 結果 |
|---|---|
| Hard FN 件数 | {metrics.get('hard', {}).get('confusion', {}).get('fn', 0)} |
| Soft FN 件数 | {metrics.get('soft', {}).get('confusion', {}).get('fn', 0)} |
| Understanding-Linked 率（代理値） | {fmt_num(rooted.get('rate_percent'))}% |

### 3.3 Multi-Constraint Partial Detection Rate

| 指標 | 結果 |
|---|---|
| Multi 関連失敗の存在 | {summary['base_score_3']['low'] > 0 or summary['base_score_3']['partial'] > 0} |

### 3.4 Token Usage

| 指標 | 結果 |
|---|---:|
| Prompt Tokens | {token_usage.get('prompt_tokens', 0)} |
| Completion Tokens | {token_usage.get('completion_tokens', 0)} |
| Total Tokens | {token_usage.get('total_tokens', 0)} |
| Avg Tokens / Scenario | {fmt_num(token_usage.get('avg_total_tokens_per_scenario', 0), 2)} |
| Avg LLM Calls / Scenario | {fmt_num(token_usage.get('avg_llm_calls_per_scenario', 0), 2)} |

## 4. 参照ファイル

- ../../logs/{summary['run_name']}/metrics.json
- ../../logs/{summary['run_name']}/scenario_scoreboard.csv
- ../../logs/{summary['run_name']}/scenario_scoreboard_failures.csv
- ../../logs/{summary['run_name']}/manual_labeling/error_analysis_consistency_review_llm.csv
- ../../logs/{summary['run_name']}/manual_labeling/error_analysis_hard_soft_review_llm.csv
- ../../logs/{summary['run_name']}/manual_labeling/multi_constraint_review_llm.csv
"""


def write_report_bundle(run_dir: Path, output_root: Path) -> Path:
    summary = build_summary(run_dir)

    report_dir = output_root / run_dir.name
    report_dir.mkdir(parents=True, exist_ok=True)

    (report_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    (report_dir / "README.md").write_text(build_readme(summary), encoding="utf-8")
    (report_dir / "RESULTS_AND_CONSIDERATIONS.md").write_text(build_results_and_considerations(summary), encoding="utf-8")
    (report_dir / "CRITERIA_RESULT_MAPPING.md").write_text(build_criteria_mapping(summary), encoding="utf-8")

    source_html = run_dir / "scenario_report.html"
    report_html = report_dir / "scenario_report.html"
    if source_html.exists():
        report_html.write_text(source_html.read_text(encoding="utf-8"), encoding="utf-8")
    else:
        report_html.write_text(
            """<!DOCTYPE html>
<html lang=\"ja\">
<head>
  <meta charset=\"utf-8\" />
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\" />
  <title>Scenario Report</title>
</head>
<body>
  <h1>Scenario Report</h1>
  <p>scenario_report.html は元 run ディレクトリに存在しませんでした。</p>
</body>
</html>
""",
            encoding="utf-8",
        )

    return report_dir


def main() -> int:
    parser = argparse.ArgumentParser(description="Build eval report markdown files from a run directory")
    parser.add_argument("--run-dir", required=True, help="Path to eval logs run directory")
    parser.add_argument(
        "--output-dir",
        default=str(PROJECT_ROOT / "eval" / "reports"),
        help="Report output root (default: eval/reports)",
    )
    args = parser.parse_args()

    run_dir = Path(args.run_dir).resolve()
    if not run_dir.exists():
        raise SystemExit(f"run-dir not found: {run_dir}")

    output_root = Path(args.output_dir).resolve()
    report_dir = write_report_bundle(run_dir, output_root)
    print(f"Wrote report bundle: {report_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
