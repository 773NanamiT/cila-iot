#!/usr/bin/env python3
"""Calculate token/time stats from scenario files.

Default target is scenario JSON files like `s001.json` that contain:
- timings.token_usage.total_tokens
- timings.execution_time_ms

It can also parse markdown files (`*.md`) when those values are written as text.
"""

from __future__ import annotations

import argparse
import csv
import glob
import json
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from statistics import median
from typing import Iterable


@dataclass
class ScenarioMetrics:
    file_name: str
    token_count: float
    execution_time_ms: float


@dataclass
class MissingInfo:
    file_name: str
    reason: str


def _to_float(value, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _parse_scoreboard(scoreboard_csv: Path) -> tuple[dict, list[dict]]:
    if not scoreboard_csv.exists():
        return {}, [{'file_name': scoreboard_csv.name, 'reason': f'file not found: {scoreboard_csv}'}]

    grouped_scores: dict[int, list[float]] = defaultdict(list)
    all_scores: list[float] = []
    skipped: list[dict] = []

    with scoreboard_csv.open(encoding='utf-8', newline='') as f:
        reader = csv.DictReader(f)
        required = ['hard_match', 'soft_match', 'cons_match', 'base_score_3']
        for col in required:
            if col not in (reader.fieldnames or []):
                return {}, [{'file_name': scoreboard_csv.name, 'reason': f'missing column: {col}'}]

        for row in reader:
            hard = int(_to_float(row.get('hard_match', 0), 0.0))
            soft = int(_to_float(row.get('soft_match', 0), 0.0))
            cons = int(_to_float(row.get('cons_match', 0), 0.0))
            score = _to_float(row.get('base_score_3', 0), 0.0)
            match_count = hard + soft + cons
            grouped_scores[match_count].append(score)
            all_scores.append(score)

    if not all_scores:
        return {}, [{'file_name': scoreboard_csv.name, 'reason': 'no rows in scoreboard csv'}]

    by_match_count = {
        str(k): {
            'count': len(v),
            'mean_score': (sum(v) / len(v)),
        }
        for k, v in sorted(grouped_scores.items())
    }

    summary = {
        'scoreboard_csv': str(scoreboard_csv),
        'count': len(all_scores),
        'overall_mean_score': sum(all_scores) / len(all_scores),
        'mean_score_by_match_count': by_match_count,
    }
    return summary, skipped


def _get_nested_value(obj: dict, dotted_key: str):
    cur = obj
    for key in dotted_key.split('.'):
        if not isinstance(cur, dict) or key not in cur:
            return None
        cur = cur[key]
    return cur


def _extract_from_json(path: Path, token_key: str, time_key: str) -> tuple[float | None, float | None, str | None]:
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except Exception as exc:  # pragma: no cover
        return None, None, f'json parse error: {exc}'

    token = _get_nested_value(data, token_key)
    exec_ms = _get_nested_value(data, time_key)

    if token is None:
        return None, None, f'missing token key: {token_key}'
    if exec_ms is None:
        return None, None, f'missing time key: {time_key}'

    try:
        return float(token), float(exec_ms), None
    except (TypeError, ValueError):
        return None, None, 'token/time is not numeric'


def _extract_first_number(text: str, patterns: list[str]) -> float | None:
    for pat in patterns:
        match = re.search(pat, text, flags=re.IGNORECASE)
        if match:
            try:
                return float(match.group(1).replace(',', ''))
            except (TypeError, ValueError):
                continue
    return None


def _extract_from_markdown(path: Path) -> tuple[float | None, float | None, str | None]:
    text = path.read_text(encoding='utf-8', errors='ignore')

    token_patterns = [
        r'total[_\s-]*tokens?\s*[:=]\s*([0-9][0-9,]*(?:\.[0-9]+)?)',
        r'token(?:_count)?\s*[:=]\s*([0-9][0-9,]*(?:\.[0-9]+)?)',
    ]
    time_patterns = [
        r'execution[_\s-]*time[_\s-]*ms\s*[:=]\s*([0-9][0-9,]*(?:\.[0-9]+)?)',
        r'processing[_\s-]*time[_\s-]*ms\s*[:=]\s*([0-9][0-9,]*(?:\.[0-9]+)?)',
        r'execution[_\s-]*time\s*[:=]\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*ms',
    ]

    token = _extract_first_number(text, token_patterns)
    exec_ms = _extract_first_number(text, time_patterns)

    if token is None:
        return None, None, 'token value not found in markdown'
    if exec_ms is None:
        return None, None, 'execution_time_ms value not found in markdown'
    return token, exec_ms, None


def _summary(values: Iterable[float]) -> dict:
    vals = list(values)
    return {
        'count': len(vals),
        'min': min(vals),
        'max': max(vals),
        'median': median(vals),
        'mean': sum(vals) / len(vals),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description='Calculate min/max/median/mean for token count and execution time.')
    parser.add_argument('--scenarios-dir', required=True, help='Directory that contains scenario files (e.g., s001.json).')
    parser.add_argument('--pattern', default='s*.json', help='File glob pattern in scenarios dir. e.g. s*.json or s*.md')
    parser.add_argument('--output-dir', default=None, help='Output directory. Default: <scenarios-dir>/../analysis_stats')
    parser.add_argument('--token-key', default='timings.token_usage.total_tokens', help='JSON dotted key for token count')
    parser.add_argument('--time-key', default='timings.execution_time_ms', help='JSON dotted key for execution time in ms')
    parser.add_argument(
        '--scoreboard-csv',
        default=None,
        help='Optional scoreboard CSV for score aggregation. Default: <scenarios-dir>/../scenario_scoreboard_sorted_by_score_desc.csv',
    )
    args = parser.parse_args()

    scenarios_dir = Path(args.scenarios_dir).resolve()
    if not scenarios_dir.exists() or not scenarios_dir.is_dir():
        raise SystemExit(f'scenarios dir not found: {scenarios_dir}')

    files = sorted(Path(p) for p in glob.glob(str(scenarios_dir / args.pattern)))
    if not files:
        raise SystemExit(f'no files found: {scenarios_dir / args.pattern}')

    output_dir = Path(args.output_dir).resolve() if args.output_dir else (scenarios_dir.parent / 'analysis_stats')
    output_dir.mkdir(parents=True, exist_ok=True)

    rows: list[ScenarioMetrics] = []
    missing: list[MissingInfo] = []

    for path in files:
        if path.suffix.lower() == '.json':
            token, exec_ms, err = _extract_from_json(path, args.token_key, args.time_key)
        elif path.suffix.lower() == '.md':
            token, exec_ms, err = _extract_from_markdown(path)
        else:
            token, exec_ms, err = None, None, f'unsupported extension: {path.suffix}'

        if err:
            missing.append(MissingInfo(file_name=path.name, reason=err))
            continue

        rows.append(ScenarioMetrics(file_name=path.name, token_count=token, execution_time_ms=exec_ms))

    if not rows:
        raise SystemExit('no valid files found after parsing; check keys/pattern')

    token_values = [r.token_count for r in rows]
    time_values = [r.execution_time_ms for r in rows]

    token_stats = _summary(token_values)
    time_stats = _summary(time_values)

    min_token = token_stats['min']
    max_token = token_stats['max']
    min_time = time_stats['min']
    max_time = time_stats['max']
    default_scoreboard_csv = scenarios_dir.parent / 'scenario_scoreboard_sorted_by_score_desc.csv'
    scoreboard_csv = Path(args.scoreboard_csv).resolve() if args.scoreboard_csv else default_scoreboard_csv
    score_summary, score_skipped = _parse_scoreboard(scoreboard_csv)

    stats = {
        'scenarios_dir': str(scenarios_dir),
        'pattern': args.pattern,
        'json_keys': {
            'token_key': args.token_key,
            'time_key': args.time_key,
        },
        'files_found': len(files),
        'files_parsed': len(rows),
        'files_skipped': len(missing),
        'token_count': {
            **token_stats,
            'min_files': [r.file_name for r in rows if r.token_count == min_token],
            'max_files': [r.file_name for r in rows if r.token_count == max_token],
        },
        'execution_time_ms': {
            **time_stats,
            'min_files': [r.file_name for r in rows if r.execution_time_ms == min_time],
            'max_files': [r.file_name for r in rows if r.execution_time_ms == max_time],
        },
        'score': score_summary,
        'skipped_files': [m.__dict__ for m in missing],
        'skipped_score_files': score_skipped,
    }

    csv_path = output_dir / 'scenario_token_time_values.csv'
    with csv_path.open('w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['file_name', 'token_count', 'execution_time_ms'])
        for row in rows:
            writer.writerow([row.file_name, int(row.token_count) if row.token_count.is_integer() else row.token_count, row.execution_time_ms])

    stats_path = output_dir / 'scenario_token_time_stats.json'
    stats_path.write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding='utf-8')

    print(f'Parsed files: {len(rows)} / {len(files)}')
    print(f'Wrote: {csv_path}')
    print(f'Wrote: {stats_path}')
    print('Token count stats:', token_stats)
    print('Execution time stats (ms):', time_stats)
    if score_summary:
        print('Overall mean score:', score_summary.get('overall_mean_score'))
    elif score_skipped:
        print('Score aggregation skipped:', score_skipped)

    return 0


if __name__ == '__main__':
    raise SystemExit(main())
