#!/usr/bin/env python3
"""Generate runtime distribution plots for comparative runs A/B/C/D.

Outputs 5 PNG files:
- runtime_distribution_A.png
- runtime_distribution_B.png
- runtime_distribution_C.png
- runtime_distribution_D.png
- runtime_distribution_overlay_ABCD.png
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict

import matplotlib.pyplot as plt
import pandas as pd


CSV_PATHS_DEFAULT = {
    "A": Path("v5_cila_iot/eval/logs/comparative/comparison_20260414_230735/A/scenario_scoreboard.csv"),
    "B": Path("v5_cila_iot/eval/logs/comparative/comparison_20260414_230735/B/scenario_scoreboard.csv"),
    "C": Path("v5_cila_iot/eval/logs/comparative/comparison_20260415_101621/C/scenario_scoreboard.csv"),
    "D": Path("v5_cila_iot/eval/logs/comparative/comparison_20260415_101621/D/scenario_scoreboard.csv"),
}

COLORS = {
    "A": "#1f77b4",
    "B": "#ff7f0e",
    "C": "#2ca02c",
    "D": "#d62728",
}


def load_runtime_seconds(csv_path: Path) -> pd.Series:
    df = pd.read_csv(csv_path)
    if "execution_time_ms" not in df.columns:
        raise ValueError(f"execution_time_ms column not found: {csv_path}")

    sec = pd.to_numeric(df["execution_time_ms"], errors="coerce") / 1000.0
    sec = sec.dropna()
    if sec.empty:
        raise ValueError(f"no valid execution_time_ms values: {csv_path}")
    return sec


def add_stat_lines(ax: plt.Axes, sec: pd.Series, color: str) -> None:
    mean_val = sec.mean()
    median_val = sec.median()
    ax.axvline(mean_val, color=color, linestyle="--", linewidth=1.5, alpha=0.9, label=f"mean={mean_val:.2f}s")
    ax.axvline(median_val, color=color, linestyle=":", linewidth=1.5, alpha=0.9, label=f"median={median_val:.2f}s")


def annotate_outliers(ax: plt.Axes, sec: pd.Series, x_max_sec: float, color: str) -> None:
    outliers = sec[sec > x_max_sec]
    if outliers.empty:
        return

    txt = f"outliers (>{x_max_sec:.0f}s): n={len(outliers)}, max={outliers.max():.2f}s"
    ax.text(
        0.98,
        0.95,
        txt,
        transform=ax.transAxes,
        ha="right",
        va="top",
        fontsize=9,
        color=color,
        bbox={"facecolor": "white", "alpha": 0.8, "edgecolor": color},
    )


def plot_single_variant(variant: str, sec: pd.Series, out_dir: Path, bins: int, x_max_sec: float) -> None:
    fig, ax = plt.subplots(figsize=(10, 6))
    color = COLORS[variant]

    # Show the main distribution within the fixed x-axis range.
    ax.hist(sec[sec <= x_max_sec], bins=bins, range=(0, x_max_sec), color=color, alpha=0.75, edgecolor="black")
    add_stat_lines(ax, sec, color)
    annotate_outliers(ax, sec, x_max_sec, color)

    ax.set_title(f"Runtime Distribution - Variant {variant}")
    ax.set_xlabel("Execution Time (seconds)")
    ax.set_ylabel("Scenario Count")
    ax.set_xlim(0, x_max_sec)
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(loc="upper right")

    out_path = out_dir / f"runtime_distribution_{variant}.png"
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def plot_overlay(runtime_by_variant: Dict[str, pd.Series], out_dir: Path, bins: int, x_max_sec: float) -> None:
    fig, ax = plt.subplots(figsize=(11, 6.5))

    annotation_lines = []

    for variant, sec in runtime_by_variant.items():
        color = COLORS[variant]
        sec_in = sec[sec <= x_max_sec]
        ax.hist(
            sec_in,
            bins=bins,
            range=(0, x_max_sec),
            histtype="step",
            linewidth=2.0,
            color=color,
            label=f"{variant} (n={len(sec)}, mean={sec.mean():.2f}s, med={sec.median():.2f}s)",
        )

        outliers = sec[sec > x_max_sec]
        if not outliers.empty:
            annotation_lines.append(f"{variant}: n={len(outliers)}, max={outliers.max():.2f}s")

    ax.set_title("Runtime Distribution Overlay - Variants A/B/C/D")
    ax.set_xlabel("Execution Time (seconds)")
    ax.set_ylabel("Scenario Count")
    ax.set_xlim(0, x_max_sec)
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(loc="upper right", fontsize=9)

    if annotation_lines:
        ax.text(
            0.98,
            0.82,
            "outliers (>120s)\n" + "\n".join(annotation_lines),
            transform=ax.transAxes,
            ha="right",
            va="top",
            fontsize=9,
            bbox={"facecolor": "white", "alpha": 0.8, "edgecolor": "black"},
        )

    out_path = out_dir / "runtime_distribution_overlay_ABCD.png"
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Plot runtime distributions for A/B/C/D comparative results")
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path("."),
        help="Repository root path (default: current directory)",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("v5_cila_iot/eval/reports/runtime_distribution_20260415"),
        help="Output directory for PNG files",
    )
    parser.add_argument("--bins", type=int, default=30, help="Histogram bins")
    parser.add_argument("--x-max-sec", type=float, default=120.0, help="Fixed x-axis max in seconds")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    repo_root = args.repo_root.resolve()
    out_dir = (repo_root / args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    runtime_by_variant: Dict[str, pd.Series] = {}
    for variant, rel_path in CSV_PATHS_DEFAULT.items():
        csv_path = (repo_root / rel_path).resolve()
        runtime_by_variant[variant] = load_runtime_seconds(csv_path)

    for variant in ["A", "B", "C", "D"]:
        plot_single_variant(variant, runtime_by_variant[variant], out_dir, args.bins, args.x_max_sec)

    plot_overlay(runtime_by_variant, out_dir, args.bins, args.x_max_sec)

    print(f"Generated 5 plots in: {out_dir}")
    for name in [
        "runtime_distribution_A.png",
        "runtime_distribution_B.png",
        "runtime_distribution_C.png",
        "runtime_distribution_D.png",
        "runtime_distribution_overlay_ABCD.png",
    ]:
        print(out_dir / name)


if __name__ == "__main__":
    main()
