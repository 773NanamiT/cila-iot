#!/usr/bin/env python3
"""Generate visualizations of scenario scoreboard results.

Outputs:
- scenario_scores_distribution.png
- constraint_match_rates.png
- llm_scores_distribution.png
- error_buckets_breakdown.png
- score_summary_report.html
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any
from collections import Counter

try:
    import matplotlib.pyplot as plt
    import matplotlib
    matplotlib.use('Agg')
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False

try:
    import seaborn as sns
    HAS_SEABORN = True
except ImportError:
    HAS_SEABORN = False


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


def generate_distribution_chart(rows: list[dict[str, Any]], output_path: Path) -> None:
    """Base score (0-3) distribution."""
    if not HAS_MATPLOTLIB:
        print(f"Skipped {output_path.name} (matplotlib not installed)")
        return

    scores = [_to_int(r.get("base_score_3", 0)) for r in rows]
    counts = Counter(scores)
    labels = ["0", "1", "2", "3"]
    values = [counts.get(i, 0) for i in range(4)]

    fig, ax = plt.subplots(figsize=(8, 6))
    colors = ["#d62728", "#ff7f0e", "#ffbb78", "#2ca02c"]
    bars = ax.bar(labels, values, color=colors, alpha=0.7, edgecolor="black", linewidth=1.5)

    for bar, val in zip(bars, values):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, height, str(int(val)), 
                ha="center", va="bottom", fontsize=11, fontweight="bold")

    ax.set_xlabel("Base Score", fontsize=12, fontweight="bold")
    ax.set_ylabel("Count", fontsize=12, fontweight="bold")
    ax.set_title("Base Score Distribution (0-3)", fontsize=14, fontweight="bold")
    ax.set_ylim(0, max(values) * 1.15 if values else 1)
    ax.grid(axis="y", alpha=0.3, linestyle="--")
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"Wrote: {output_path}")


def generate_constraint_match_rates(rows: list[dict[str, Any]], output_path: Path) -> None:
    """Hard / Soft / Consistency match rates."""
    if not HAS_MATPLOTLIB:
        print(f"Skipped {output_path.name} (matplotlib not installed)")
        return

    hard_match = sum(_to_int(r.get("hard_match", 0)) for r in rows)
    soft_match = sum(_to_int(r.get("soft_match", 0)) for r in rows)
    cons_match = sum(_to_int(r.get("cons_match", 0)) for r in rows)
    total = len(rows)

    hard_rate = (hard_match / total * 100) if total else 0
    soft_rate = (soft_match / total * 100) if total else 0
    cons_rate = (cons_match / total * 100) if total else 0

    fig, ax = plt.subplots(figsize=(8, 6))
    constraints = ["Hard", "Soft", "Consistency"]
    rates = [hard_rate, soft_rate, cons_rate]
    colors = ["#1f77b4", "#ff7f0e", "#2ca02c"]
    bars = ax.bar(constraints, rates, color=colors, alpha=0.7, edgecolor="black", linewidth=1.5)

    for bar, rate, matched in zip(bars, rates, [hard_match, soft_match, cons_match]):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, height, 
                f"{rate:.1f}%\n({int(matched)}/{total})",
                ha="center", va="bottom", fontsize=11, fontweight="bold")

    ax.set_ylabel("Match Rate (%)", fontsize=12, fontweight="bold")
    ax.set_title("Constraint Match Rates", fontsize=14, fontweight="bold")
    ax.set_ylim(0, 110)
    ax.axhline(y=100, color="gray", linestyle="--", linewidth=1, alpha=0.5)
    ax.grid(axis="y", alpha=0.3, linestyle="--")
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"Wrote: {output_path}")


def generate_llm_scores_distribution(rows: list[dict[str, Any]], output_path: Path) -> None:
    """LLM score distributions (cons, hard, soft, total)."""
    if not HAS_MATPLOTLIB:
        print(f"Skipped {output_path.name} (matplotlib not installed)")
        return

    cons_scores = [_to_float(r.get("llm_cons_total", 0)) for r in rows if _to_float(r.get("llm_cons_total", 0)) > 0]
    hard_scores = [_to_float(r.get("llm_hard_total", 0)) for r in rows if _to_float(r.get("llm_hard_total", 0)) > 0]
    soft_scores = [_to_float(r.get("llm_soft_total", 0)) for r in rows if _to_float(r.get("llm_soft_total", 0)) > 0]

    fig, axes = plt.subplots(1, 3, figsize=(15, 4))

    for ax, scores, title, color in zip(axes, 
                                         [cons_scores, hard_scores, soft_scores],
                                         ["Consistency", "Hard", "Soft"],
                                         ["#2ca02c", "#1f77b4", "#ff7f0e"]):
        if scores:
            ax.hist(scores, bins=5, color=color, alpha=0.7, edgecolor="black", linewidth=1.5)
            ax.set_title(f"{title} LLM Scores (n={len(scores)})", fontweight="bold")
            ax.set_xlabel("Score")
            ax.set_ylabel("Count")
            ax.grid(axis="y", alpha=0.3, linestyle="--")
        else:
            ax.text(0.5, 0.5, "No data", ha="center", va="center", fontsize=12)
            ax.set_title(f"{title} LLM Scores", fontweight="bold")

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"Wrote: {output_path}")


def generate_error_buckets_breakdown(rows: list[dict[str, Any]], output_path: Path) -> None:
    """Error bucket (C, H, S, M) distribution."""
    if not HAS_MATPLOTLIB:
        print(f"Skipped {output_path.name} (matplotlib not installed)")
        return

    buckets = Counter()
    for r in rows:
        if r.get("llm_cons_bucket"):
            buckets[f"Cons: {r.get('llm_cons_bucket')}"] += 1
        if r.get("llm_hard_bucket"):
            buckets[f"Hard: {r.get('llm_hard_bucket')}"] += 1
        if r.get("llm_soft_bucket"):
            buckets[f"Soft: {r.get('llm_soft_bucket')}"] += 1
        if r.get("llm_multi_bucket"):
            buckets[f"Multi: {r.get('llm_multi_bucket')}"] += 1

    if not buckets:
        print(f"Skipped {output_path.name} (no error buckets found)")
        return

    fig, ax = plt.subplots(figsize=(10, 6))
    labels = list(buckets.keys())
    values = list(buckets.values())
    colors_list = plt.cm.Set3(range(len(labels)))
    wedges, texts, autotexts = ax.pie(values, labels=labels, autopct="%1.1f%%", 
                                        colors=colors_list, startangle=90, textprops={"fontsize": 10})
    for autotext in autotexts:
        autotext.set_color("black")
        autotext.set_fontweight("bold")
    ax.set_title("Error Bucket Distribution", fontsize=14, fontweight="bold")
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"Wrote: {output_path}")


def generate_html_report(rows: list[dict[str, Any]], output_path: Path, run_dir: Path) -> None:
    """Generate summary HTML report."""
    total = len(rows)
    base_3_count = sum(1 for r in rows if _to_int(r.get("base_score_3", 0)) == 3)
    base_2_count = sum(1 for r in rows if _to_int(r.get("base_score_3", 0)) == 2)
    base_1_count = sum(1 for r in rows if _to_int(r.get("base_score_3", 0)) == 1)
    base_0_count = sum(1 for r in rows if _to_int(r.get("base_score_3", 0)) == 0)

    hard_match = sum(_to_int(r.get("hard_match", 0)) for r in rows)
    soft_match = sum(_to_int(r.get("soft_match", 0)) for r in rows)
    cons_match = sum(_to_int(r.get("cons_match", 0)) for r in rows)

    avg_exec_time = sum(_to_float(r.get("execution_time_ms", 0)) for r in rows) / total if total else 0

    accept_count = sum(1 for r in rows if r.get("decision") == "ACCEPT")
    reject_count = sum(1 for r in rows if r.get("decision") == "REJECT")
    adjust_count = sum(1 for r in rows if r.get("decision") == "ADJUST")

    html = f"""<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Scenario Scoreboard Report</title>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 20px;
            background-color: #f5f5f5;
        }}
        h1 {{
            color: #333;
            border-bottom: 3px solid #2c3e50;
            padding-bottom: 10px;
        }}
        .summary-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 15px;
            margin: 20px 0;
        }}
        .card {{
            background: white;
            padding: 15px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            border-left: 5px solid #3498db;
        }}
        .card h3 {{
            margin-top: 0;
            color: #2c3e50;
            font-size: 14px;
            text-transform: uppercase;
        }}
        .card .value {{
            font-size: 28px;
            font-weight: bold;
            color: #3498db;
        }}
        .card .detail {{
            font-size: 12px;
            color: #7f8c8d;
            margin-top: 8px;
        }}
        .section {{
            background: white;
            padding: 20px;
            margin: 20px 0;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        .chart {{
            margin: 20px 0;
        }}
        .chart img {{
            max-width: 100%;
            border-radius: 4px;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 10px;
        }}
        table th {{
            background: #2c3e50;
            color: white;
            padding: 10px;
            text-align: left;
            font-weight: bold;
        }}
        table td {{
            padding: 8px;
            border-bottom: 1px solid #ecf0f1;
        }}
        table tr:nth-child(even) {{
            background: #f9f9f9;
        }}
        .green {{
            color: #27ae60;
            font-weight: bold;
        }}
        .orange {{
            color: #e67e22;
            font-weight: bold;
        }}
        .red {{
            color: #e74c3c;
            font-weight: bold;
        }}
    </style>
</head>
<body>
    <h1>📊 Scenario Scoreboard Analysis Report</h1>
    <p><strong>Run directory:</strong> {run_dir.name}</p>
    <p><strong>Date:</strong> {Path(run_dir / 'run_summary.csv').stat().st_mtime if (run_dir / 'run_summary.csv').exists() else 'N/A'}</p>
    
    <div class="section">
        <h2>Overall Statistics</h2>
        <div class="summary-grid">
            <div class="card">
                <h3>Total Scenarios</h3>
                <div class="value">{total}</div>
            </div>
            <div class="card">
                <h3>Perfect Score (3/3)</h3>
                <div class="value green">{base_3_count}</div>
                <div class="detail">{base_3_count/total*100:.1f}% success rate</div>
            </div>
            <div class="card">
                <h3>Partial Score (2/3)</h3>
                <div class="value orange">{base_2_count}</div>
                <div class="detail">{base_2_count/total*100 if total > 0 else 0:.1f}%</div>
            </div>
            <div class="card">
                <h3>Low Score (0-1/3)</h3>
                <div class="value red">{base_0_count + base_1_count}</div>
                <div class="detail">{(base_0_count + base_1_count)/total*100 if total > 0 else 0:.1f}%</div>
            </div>
        </div>
    </div>

    <div class="section">
        <h2>Constraint Match Rates</h2>
        <table>
            <tr>
                <th>Constraint Type</th>
                <th>Matched</th>
                <th>Rate</th>
            </tr>
            <tr>
                <td><strong>Hard</strong></td>
                <td>{hard_match} / {total}</td>
                <td><span class="{'green' if hard_match == total else 'orange'}">{hard_match/total*100 if total > 0 else 0:.1f}%</span></td>
            </tr>
            <tr>
                <td><strong>Soft</strong></td>
                <td>{soft_match} / {total}</td>
                <td><span class="{'green' if soft_match == total else 'orange'}">{soft_match/total*100 if total > 0 else 0:.1f}%</span></td>
            </tr>
            <tr>
                <td><strong>Consistency</strong></td>
                <td>{cons_match} / {total}</td>
                <td><span class="{'green' if cons_match == total else 'orange'}">{cons_match/total*100 if total > 0 else 0:.1f}%</span></td>
            </tr>
        </table>
    </div>

    <div class="section">
        <h2>Decision Distribution</h2>
        <table>
            <tr>
                <th>Decision</th>
                <th>Count</th>
                <th>Rate</th>
            </tr>
            <tr>
                <td><strong>ACCEPT</strong></td>
                <td>{accept_count}</td>
                <td>{accept_count/total*100 if total > 0 else 0:.1f}%</td>
            </tr>
            <tr>
                <td><strong>REJECT</strong></td>
                <td>{reject_count}</td>
                <td>{reject_count/total*100 if total > 0 else 0:.1f}%</td>
            </tr>
            <tr>
                <td><strong>ADJUST</strong></td>
                <td>{adjust_count}</td>
                <td>{adjust_count/total*100 if total > 0 else 0:.1f}%</td>
            </tr>
        </table>
    </div>

    <div class="section">
        <h2>Performance Metrics</h2>
        <table>
            <tr>
                <th>Metric</th>
                <th>Value</th>
            </tr>
            <tr>
                <td><strong>Average Execution Time</strong></td>
                <td>{avg_exec_time:.2f} ms</td>
            </tr>
            <tr>
                <td><strong>Avg Time per Scenario</strong></td>
                <td>{avg_exec_time/1000:.2f} s</td>
            </tr>
        </table>
    </div>

    <div class="section">
        <h2>Visualizations</h2>
        <div class="chart">
            <h3>Base Score Distribution</h3>
            <img src="scenario_scores_distribution.png" alt="Base Score Distribution">
        </div>
        <div class="chart">
            <h3>Constraint Match Rates</h3>
            <img src="constraint_match_rates.png" alt="Constraint Match Rates">
        </div>
        <div class="chart">
            <h3>LLM Scores Distribution</h3>
            <img src="llm_scores_distribution.png" alt="LLM Scores Distribution">
        </div>
        <div class="chart">
            <h3>Error Buckets Breakdown</h3>
            <img src="error_buckets_breakdown.png" alt="Error Buckets">
        </div>
    </div>

    <footer style="margin-top: 40px; padding: 20px; background: #ecf0f1; border-radius: 4px; font-size: 12px; color: #7f8c8d;">
        <p>Generated by build_visualizations.py</p>
    </footer>
</body>
</html>
"""
    output_path.write_text(html, encoding="utf-8")
    print(f"Wrote: {output_path}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate scoreboard visualizations")
    parser.add_argument("--run-dir", required=True, help="Path to eval logs run directory")
    args = parser.parse_args()

    run_dir = Path(args.run_dir).resolve()
    if not run_dir.exists():
        raise SystemExit(f"run-dir not found: {run_dir}")

    scoreboard_csv = run_dir / "scenario_scoreboard.csv"
    if not scoreboard_csv.exists():
        raise SystemExit(f"scenario_scoreboard.csv not found: {scoreboard_csv}")

    rows = _read_csv(scoreboard_csv)
    if not rows:
        raise SystemExit(f"No data in {scoreboard_csv}")

    print(f"Analyzing {len(rows)} scenarios...")

    # Generate charts
    generate_distribution_chart(rows, run_dir / "scenario_scores_distribution.png")
    generate_constraint_match_rates(rows, run_dir / "constraint_match_rates.png")
    generate_llm_scores_distribution(rows, run_dir / "llm_scores_distribution.png")
    generate_error_buckets_breakdown(rows, run_dir / "error_buckets_breakdown.png")
    generate_html_report(rows, run_dir / "scenario_report.html", run_dir)

    print("-")
    print(f"Summary visualization files created in {run_dir.name}/")
    print("Open scenario_report.html to view the full report.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
