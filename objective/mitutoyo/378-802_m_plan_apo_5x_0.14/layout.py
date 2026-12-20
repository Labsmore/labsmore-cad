"""Mitutoyo M Plan Apo 5× / 0.14. Revision suffix not visible in the captures."""
import os
from pathlib import Path

PROJECT = Path(__file__).resolve().parent
ROOT = PROJECT.parents[2]
NAME = PROJECT.name
OUT = Path(os.environ.get("PROVER_OUT") or ROOT / "out") / PROJECT.relative_to(ROOT)
LENGTH = 61.0  # shoulder to specimen end, mm
MAG = 5
