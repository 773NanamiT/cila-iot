#!/usr/bin/env python3
"""
Ensure per-scenario devices.yaml include canonical actions defined in
evaluation/datasets/_meta/rules/hard.yaml. For devices that appear in the
hard rules, this script will add the canonical action to the device's
`actions` list (if not already present).

Creates a `.bak` backup before overwriting each file.
"""
from pathlib import Path
import yaml
import argparse


def load_hard_rules(path: Path):
    data = yaml.safe_load(path.read_text(encoding='utf-8'))
    mapping = {}
    if isinstance(data, list):
        for entry in data:
            if not isinstance(entry, dict):
                continue
            dev = entry.get('device')
            act = entry.get('action')
            if dev and act:
                mapping[str(dev)] = act
    return mapping


def canonicalize_devices(scenarios_root: Path, hard_rules_path: Path):
    mapping = load_hard_rules(hard_rules_path)
    print(f"Loaded {len(mapping)} canonical device->action mappings from {hard_rules_path}")

    changed = 0
    total = 0
    for sdir in sorted(scenarios_root.iterdir()):
        if not sdir.is_dir():
            continue
        dev_file = sdir / 'devices.yaml'
        if not dev_file.exists():
            continue
        total += 1
        data = yaml.safe_load(dev_file.read_text(encoding='utf-8')) or {}
        updated = False
        if isinstance(data, dict):
            for dev, info in data.items():
                if dev in mapping:
                    canonical_action = mapping[dev]
                    # if info is dict with 'actions' list
                    if isinstance(info, dict):
                        acts = info.get('actions')
                        if acts is None:
                            info['actions'] = [canonical_action]
                            updated = True
                        elif canonical_action not in acts:
                            acts.append(canonical_action)
                            # keep deterministic order: sort strings
                            try:
                                info['actions'] = sorted(list(dict.fromkeys(acts)))
                            except Exception:
                                info['actions'] = list(dict.fromkeys(acts))
                            updated = True
                    else:
                        # if device maps to a scalar/list directly, normalize
                        if isinstance(info, list):
                            if mapping[dev] not in info:
                                info.append(mapping[dev])
                                updated = True
                        else:
                            # unknown type, replace with canonical shape
                            data[dev] = {'actions': [mapping[dev]]}
                            updated = True

        if updated:
            bak = dev_file.with_suffix('.yaml.bak')
            dev_file.replace(bak)
            # write updated content to original path
            with open(dev_file, 'w', encoding='utf-8') as f:
                yaml.safe_dump(data, f, sort_keys=False, allow_unicode=True)
            changed += 1
            print(f"Patched: {dev_file} (backup: {bak.name})")

    print(f"Completed. Scanned {total} devices.yaml files, patched {changed} files.")


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--scenarios-root', default='evaluation_scenarios/auto_scenarios_sets')
    p.add_argument('--hard-rules', default='evaluation/datasets/auto_scenarios_sets/_meta/rules/hard.yaml')
    args = p.parse_args()

    scen_root = Path(args.scenarios_root)
    hard_path = Path(args.hard_rules)
    if not scen_root.exists():
        print(f"Scenarios root not found: {scen_root}")
        return 1
    if not hard_path.exists():
        print(f"Hard rules file not found: {hard_path}")
        return 1

    canonicalize_devices(scen_root, hard_path)


if __name__ == '__main__':
    raise SystemExit(main())
