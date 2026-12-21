"""Standalone FB0010 exports and studio views. Datum: objective seating face."""
import os
from pathlib import Path

PROJECT = Path(__file__).resolve().parent
ROOT = PROJECT.parents[1]
NAME = PROJECT.name
OUT = Path(os.environ.get("PROVER_OUT") or ROOT / "out") / PROJECT.relative_to(ROOT)
LENGTH = 0  # No material below the objective shoulder.
MAG = None
CAMERA_DISTANCE = 565

# Azimuth, elevation, roll, horizontal span (mm) and resolution.
VIEWS = {
    "front": (25, 21, -12, 164, (2112, 2688)),
    "rear": (154, -26, 18, 162, (2112, 2688)),
    "objective": (19, -55, -30, 129, (2304, 1728)),
    "camera": (15, 38, -26, 73, (2112, 1920)),
}
FOCUS = {
    "front": (16, 0, 83),
    "rear": (23, 0, 76),
    "objective": (29, 0, 24),
    "camera": (0, 0, 148),
}
EXTRA_PANELS = (
    (-64, 8, 17, 61, 1.35, (0.86, 0.93, 1)),
    (145, 24, 12, 56, 2.2, (0.80, 0.90, 1)),
    (0, -73, 170, 18, 1.6),
    (167, 40, 16, 20, 2.4, (0.91, 0.96, 1)),
)
