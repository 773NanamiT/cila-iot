#!/usr/bin/env python3
"""
Normalize `user_request` fields inside per-scenario `results.csv` files.

This script will:
 - Scan the canonical `evaluation/outputs/*/results.csv` (falls back to
     legacy `analysis_outputs/*/results.csv` when present).
 - Read rows and attempt to parse `user_request` repeatedly to remove
     nested JSON-encoding layers.
 - Replace `user_request` with a plain string (or empty string) and
     write back to the same file after creating a `.bak` backup.

Run from the `evaluation/` root:
python3 scripts/normalize_user_request.py
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ANALYSIS = ROOT / "outputs"
if not ANALYSIS.exists():
    ANALYSIS = ROOT / "analysis_outputs"


def _unwrap_user_request(val):
    if val is None:
        return ""
    if isinstance(val, str):
        cur = val
        # try multiple decode attempts to remove nested JSON quoting
        for _ in range(6):
            cur_strip = cur.strip()
            # if it's a quoted JSON string (e.g. "some text"), try loads
            try:
                parsed = json.loads(cur_strip)
            except Exception:
                parsed = None
            if isinstance(parsed, str):
                cur = parsed
                continue
            elif isinstance(parsed, (dict, list)):
                # keep JSON dump of object for readability
                return json.dumps(parsed, ensure_ascii=False)
            else:
                # couldn't parse into JSON string/object, return current string
                return cur
        return cur
    else:
        # non-string -> dump as JSON
        try:
            return json.dumps(val, ensure_ascii=False)
        except Exception:
            return str(val)


def normalize_all():
    if not ANALYSIS.exists():
        print("No per-scenario results found (check evaluation/outputs or legacy analysis_outputs). Nothing to do.")
        return

    for d in sorted(ANALYSIS.iterdir()):
        if not d.is_dir():
            continue
        csvp = d / "results.csv"
        if not csvp.exists():
            continue
        print(f"Normalizing: {csvp}")
        rows = []
        with open(csvp, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            fieldnames = list(reader.fieldnames or [])
            # ensure user_request column exists in output
            if 'user_request' not in fieldnames:
                fieldnames.append('user_request')
            for r in reader:
                # Normalize user_request
                ur = r.get('user_request')
                r['user_request'] = _unwrap_user_request(ur)
                rows.append(r)
        # Determine final fieldnames from original header + any keys seen in rows
        seen_keys = set(fieldnames)
        for r in rows:
            for k in r.keys():
                if k is not None:
                    seen_keys.add(k)
        final_fieldnames = [f for f in fieldnames if f is not None]
        # append any additional keys preserving insertion order
        for k in seen_keys:
            if k not in final_fieldnames:
                final_fieldnames.append(k)

        # backup and write cleaned file (skip if backup already exists)
        bak = csvp.with_suffix('.csv.bak')
        if not bak.exists():
            csvp.rename(bak)
            with open(csvp, 'w', encoding='utf-8', newline='') as f:
                w = csv.DictWriter(f, fieldnames=final_fieldnames)
                w.writeheader()
                for r in rows:
                    # ensure we only write keys in final_fieldnames and avoid None keys
                    outrow = {k: (r.get(k) if k in r else "") for k in final_fieldnames}
                    w.writerow(outrow)
            print(f"Wrote cleaned: {csvp} (backup at {bak})")
        else:
            print(f"Backup already exists for {csvp}, skipping overwrite.")


if __name__ == '__main__':
    normalize_all()
