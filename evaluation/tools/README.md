# evaluation/tools

Shared command-line tools and scripts used during evaluation. Keep runnable utilities here; keep pure helper functions in `evaluation/utils/`.

- `generators/`
  - `intent_template.py`, `resolution_template.py`: generate manual-evaluation templates.
  - `adjustment_intent/`, `adjustment_resolution/`: aggregate manual-evaluation results per method.
- `metrics/`: metric calculators for adjustment intent/resolution.
- `manual_evaluation/`: reserved for hand-evaluation workflows (kept for ongoing manual eval use).
- `test_utils/`: small debug helpers for loading YAML safely.

**Note:** One-off migration/cleanup scripts (e.g., `fix_devices_yaml_quotes`, `migrate_rules_to_category`) have been moved to `scripts/legacy_archive/` to avoid accidental execution.
