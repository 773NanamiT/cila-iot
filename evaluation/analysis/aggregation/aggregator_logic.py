import csv
import json
from pathlib import Path

from evaluation.utils.io_utils import DEFAULT_FIELDS, read_latest_row


def safe_bool(val):
    if val is None:
        return False
    if isinstance(val, bool):
        return val
    s = str(val).strip()
    if not s:
        return False
    if s.lower() in ('true', '1', 'yes'):
        return True
    try:
        obj = json.loads(s)
        if isinstance(obj, dict):
            if 'conflict' in obj:
                return bool(obj.get('conflict'))
            return bool(obj)
        return bool(obj)
    except Exception:
        return False


def main():
    ROOT = Path(__file__).resolve().parents[3]
    # prefer evaluation/outputs, fall back to evaluation/analysis_outputs for legacy data
    ANALYSIS = ROOT / 'evaluation' / 'outputs'
    if not ANALYSIS.exists():
        ANALYSIS = ROOT / 'evaluation' / 'analysis_outputs'
    COMBINED = ANALYSIS / 'combined_all_results.csv'
    METRICS = ANALYSIS / 'metrics_summary.csv'
    TOPS = ANALYSIS / 'tops_hard_violations.csv'

    rows = []
    total = 0
    hard_pred_count = 0
    soft_pred_count = 0
    cons_pred_count = 0
    hard_gold_count = 0
    scenarios_with_results = []

    if not ANALYSIS.exists():
        print('No per-scenario results found (check evaluation/outputs or legacy analysis_outputs)')
        return

    for d in sorted(ANALYSIS.iterdir()):
        if not d.is_dir():
            continue
        if d.name == 'auto_scenarios_sets' or d.name == 'summary':
            continue
        row = read_latest_row(d)
        if row is None:
            continue
        scenarios_with_results.append(d.name)
        total += 1
        try:
            if safe_bool(row.get('hard_pred')):
                hard_pred_count += 1
        except Exception:
            pass
        try:
            if safe_bool(row.get('soft_pred')):
                soft_pred_count += 1
        except Exception:
            pass
        try:
            if safe_bool(row.get('cons_pred')):
                cons_pred_count += 1
        except Exception:
            pass
        try:
            if safe_bool(row.get('hard_gold')):
                hard_gold_count += 1
        except Exception:
            pass

        ip = row.get('intent_pred')
        if ip and isinstance(ip, str):
            pass
        rows.append(row)

    with open(COMBINED, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=DEFAULT_FIELDS)
        writer.writeheader()
        for r in rows:
            writer.writerow({k: (r.get(k) if k in r else '') for k in DEFAULT_FIELDS})

    metrics = {
        'scenarios_with_results': total,
        'hard_pred_total': hard_pred_count,
        'soft_pred_total': soft_pred_count,
        'cons_pred_total': cons_pred_count,
        'hard_gold_total': hard_gold_count,
    }

    with open(METRICS, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['metric', 'value'])
        for k, v in metrics.items():
            w.writerow([k, v])

    top = [r['scenario_id'] for r in rows if safe_bool(r.get('hard_pred'))]
    with open(TOPS, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['scenario_id'])
        for t in top:
            w.writerow([t])

    print('Wrote combined:', COMBINED)
    print('Wrote metrics:', METRICS)
    print('Wrote tops:', TOPS)


if __name__ == '__main__':
    main()
