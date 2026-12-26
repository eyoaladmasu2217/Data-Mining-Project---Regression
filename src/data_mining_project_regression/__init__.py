"""Run the checked-out study with the active Python environment."""
from pathlib import Path
import runpy


def main() -> None:
    path = Path.cwd() / "run_study.py"
    if not path.is_file():
        raise SystemExit("Run this command from the study repository root.")
    runpy.run_path(str(path), run_name="__main__")
