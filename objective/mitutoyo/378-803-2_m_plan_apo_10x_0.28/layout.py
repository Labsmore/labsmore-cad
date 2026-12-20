"""Mitutoyo 378-803-2 M Plan Apo 10× / 0.28."""
import os
from pathlib import Path

PROJECT = Path(__file__).resolve().parent
ROOT = PROJECT.parents[2]
NAME = PROJECT.name
OUT = Path(os.environ.get("PROVER_OUT") or ROOT / "out") / PROJECT.relative_to(ROOT)
LENGTH = 61.5  # shoulder to specimen end, mm
MAG = 10
