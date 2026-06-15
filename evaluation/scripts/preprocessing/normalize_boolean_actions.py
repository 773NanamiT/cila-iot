#!/usr/bin/env python3
"""
Normalize boolean action tokens in devices.yaml files to 'on'/'off'.

For each `devices.yaml` under the scenarios root, the script:
 - creates a backup `devices.yaml.bak` (if not already present)
 - replaces any boolean True/False entries inside `actions` lists with the
   strings 'on' and 'off'
 - deduplicates and writes back YAML with stable ordering

Usage:
  python3 normalize_boolean_actions.py --scenarios-root evaluation_scenarios/auto_scenarios_sets
"""
from pathlib import Path
import yaml
import argparse


def normalize_actions_in_file(path: Path):
    text = path.read_text(encoding='utf-8')
    data = yaml.safe_load(text) or {}
    updated = False

    if not isinstance(data, dict):
        return False

    for dev, info in data.items():
        if isinstance(info, dict):
            acts = info.get('actions')
            if isinstance(acts, list):
                new_acts = []
                for a in acts:
                    if a is True:
                        new_acts.append('on')
                    elif a is False:
                        new_acts.append('off')
                    else:
                        new_acts.append(a)
                # dedupe while preserving order
                seen = set()
                dedup = []
                for x in new_acts:
                    if x not in seen:
                        seen.add(x)
                        dedup.append(x)
                if dedup != acts:
                    info['actions'] = dedup
                    updated = True
        elif isinstance(info, list):
            # device mapped directly to list
            new_acts = []
            for a in info:
                if a is True:
                    new_acts.append('on')
                elif a is False:
                    new_acts.append('off')
                else:
                    new_acts.append(a)
            seen = set()
            dedup = []
            for x in new_acts:
                if x not in seen:
                    seen.add(x)
                    dedup.append(x)
            if dedup != info:
                data[dev] = dedup
                updated = True

    if updated:
        bak = path.with_suffix('.yaml.bak')
        if not bak.exists():
            path.replace(bak)
        # write YAML
        with open(path, 'w', encoding='utf-8') as f:
            yaml.safe_dump(data, f, sort_keys=False, allow_unicode=True)
    return updated


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--scenarios-root', default='evaluation_scenarios/auto_scenarios_sets')
    args = p.parse_args()

    root = Path(args.scenarios_root)
    if not root.exists():
        print(f"Scenarios root not found: {root}")
        return 1

    patched = 0
    scanned = 0
    for sdir in sorted(root.iterdir()):
        if not sdir.is_dir():
            continue
        f = sdir / 'devices.yaml'
        if not f.exists():
            continue
        scanned += 1
        if normalize_actions_in_file(f):
            print(f"Normalized booleans in: {f}")
            patched += 1

    print(f"Completed. Scanned {scanned} files, normalized {patched} files.")


if __name__ == '__main__':
    raise SystemExit(main())
