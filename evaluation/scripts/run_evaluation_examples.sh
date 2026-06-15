#!/usr/bin/env zsh
# Helper script: common commands to run evaluation experiments (edit before use)

set -euo pipefail

# Assumes repo root is current working dir.
ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
echo "Repo root: ${ROOT_DIR}"

echo "1) Create & activate venv (if not already)"
python3 -m venv .venv || true
echo "To activate: source .venv/bin/activate"

echo "2) Install requirements"
pip install -r requirements.txt || true

echo "3) Dry-run restructure outputs"
python evaluation/scripts/restructure_outputs.py --dry-run || true

echo "4) Dry-run classify tools"
python evaluation/scripts/classify_tools.py --dry-run || true

echo "5) Example: run scenarios s001-s005"
cd evaluation
python run_user_requests.py --range s001-s005 || true

echo "Finished example run (check evaluation/outputs/runs; legacy data may exist under evaluation/analysis_outputs)"

exit 0
