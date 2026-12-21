"""Standalone HY-800B output paths and studio cameras."""
import os
from pathlib import Path

PROJECT = Path(__file__).resolve().parent
ROOT = PROJECT.parents[2]
NAME = PROJECT.name
OUT = Path(os.environ.get("PROVER_OUT") or ROOT / "out") / PROJECT.relative_to(ROOT)

LENGTH = 0  # Frontmost seating face is at the origin.
MAG = None
FOCUS = {"mount": (0, 0, 21), "rear": (0, 0, 17), "usb": (0, 0, 19.5)}
VIEWS = {
    "mount": (-32, -45, -6, 90, (2400, 2160)),
    "rear": (-44, 30, 0, 91, (2400, 2160)),
    "usb": (-12, -7, 0, 75, (2400, 1680)),
}
SURFACES = {
    "anodized": ([0.007, 0.008, 0.011], 0.205, 1.34),
}
EXTRA_PANELS = (
    (178, -52, 24, 12, 1.3, (0.86, 0.93, 1)),
    (-125, 5, 8, 60, 3.7, (0.80, 0.89, 1)),
    (125, 5, 7, 58, 3.2, (0.93, 0.97, 1)),
)
