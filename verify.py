"""Rebuild this case study from the included data and verify its outputs."""
from pathlib import Path
from subprocess import run
import sys

ROOT = Path(__file__).resolve().parent
STEPS = (
    "analysis.py",
    "dashboard.py",
    "tableau/package.py",
    "-m unittest -v",
)

if __name__ == "__main__":
    for step in STEPS:
        print(f"Running {step}", flush=True)
        run([sys.executable, *step.split()], cwd=ROOT, check=True)
