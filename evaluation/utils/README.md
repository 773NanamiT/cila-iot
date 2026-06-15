# evaluation/utils

Small, importable helpers reused across evaluation modules. These are intentionally lightweight and avoid side effects.

- `io.py`: CSV and YAML loaders with safe defaults.
- `io_utils.py`: Convenience helpers for reading the latest `results.csv` row and shared CSV field names.
- `output.py`: Writers for aggregate/detail CSV and Excel outputs.
- `runner_utils.py`: Thin wrappers for running subprocesses and locating the latest timestamped directory.

Guideline: keep only pure helpers here. Anything that performs larger workflows belongs in `evaluation/tools/`.
