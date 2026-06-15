#!/usr/bin/env python3
"""Normalize action tokens in critical_rules.yaml across evaluation scenarios.
Creates backups (*.bak) if not present and writes unified diffs into
`evaluation/patches_actions_normalized/`.
"""
import yaml
from pathlib import Path
import difflib
from src.cila.utils.normalization.device_normalizer import DeviceNormalizer

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS_ROOT = ROOT / 'evaluation_scenarios' / 'auto_scenarios_sets'
PATCH_DIR = ROOT / 'patches_actions_normalized'
PATCH_DIR.mkdir(parents=True, exist_ok=True)

norm = DeviceNormalizer()

modified = []

for sid in sorted(SCENARIOS_ROOT.iterdir()):
    if not sid.is_dir():
        continue
    p = sid / 'critical_rules.yaml'
    if not p.exists():
        continue

    text = p.read_text(encoding='utf-8')
    try:
        data = yaml.safe_load(text)
    except Exception as e:
        print(f"Skipping {sid.name}: YAML load error: {e}")
        continue

    # Ensure data is a list of rules
    if data is None:
        continue
    if isinstance(data, dict):
        rules = [data]
    elif isinstance(data, list):
        rules = data
    else:
        print(f"Skipping {sid.name}: unexpected YAML top-level type: {type(data)}")
        continue

    changed = False
    new_rules = []
    for r in rules:
        if not isinstance(r, dict):
            new_rules.append(r)
            continue
        action_raw = r.get('action')
        device_raw = r.get('device')
        category_raw = r.get('category')

        # Normalize action: prefer mapping via device, else via category, else map token
        try:
            if device_raw:
                mapped_cat, mapped_act = norm.normalize(device_raw, action_raw)
                new_act = mapped_act
            elif category_raw:
                # use _map_action directly
                new_act = norm._map_action(action_raw)
            else:
                new_act = norm._map_action(action_raw)
        except Exception:
            new_act = action_raw

        # If mapped to bytes or None, coerce to string
        if new_act is None:
            new_act = action_raw

        # If changed, set and mark
        if action_raw != new_act:
            r['action'] = new_act
            changed = True

        new_rules.append(r)

    if not changed:
        continue

    # backup original if not exists
    bak = p.with_suffix(p.suffix + '.bak')
    if not bak.exists():
        bak.write_text(text, encoding='utf-8')

    # write updated file
    new_text = yaml.safe_dump(new_rules, sort_keys=False, allow_unicode=True)
    p.write_text(new_text, encoding='utf-8')

    # create unified diff
    diff = difflib.unified_diff(
        bak.read_text(encoding='utf-8').splitlines(keepends=True),
        new_text.splitlines(keepends=True),
        fromfile=str(bak),
        tofile=str(p),
    )
    patch_path = PATCH_DIR / f"{sid.name}_actions.patch"
    patch_path.write_text(''.join(diff), encoding='utf-8')

    modified.append((sid.name, str(patch_path)))

# summary
print(f"Modified {len(modified)} scenario(s)")
for m in modified:
    print(m[0], '->', m[1])

if not modified:
    print('No action tokens needed normalization.')
