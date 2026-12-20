"""Use the objective's directory name as the CAD part and export name."""
import os
from pathlib import Path

PROJECT = Path(__file__).resolve().parent
ROOT = PROJECT.parents[2]
NAME = PROJECT.name
OUT = Path(os.environ.get("PROVER_OUT") or ROOT / "out") / PROJECT.relative_to(ROOT)
LENGTH = 75.0  # shoulder to specimen end, mm
MAG = 20
