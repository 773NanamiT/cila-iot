import subprocess
from pathlib import Path


def run(cmd, cwd=None):
    """Run a command via subprocess.run and raise SystemExit on failure."""
    print(f"Running: {' '.join(cmd)}")
    r = subprocess.run(cmd, cwd=cwd)
    if r.returncode != 0:
        print(f"Command failed: {' '.join(cmd)} (exit {r.returncode})")
        raise SystemExit(r.returncode)


def find_latest_dir(base: Path) -> Path:
    if not base.exists():
        raise FileNotFoundError(base)
    children = [p for p in base.iterdir() if p.is_dir()]
    if not children:
        raise FileNotFoundError(f"No subdirectories in {base}")
    children.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return children[0]


__all__ = ["run", "find_latest_dir"]
