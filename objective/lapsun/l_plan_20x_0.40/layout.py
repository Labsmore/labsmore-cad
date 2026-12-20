"""LapSun L Plan 20X, radial and axial dimensions in mm."""
import os
from pathlib import Path

PROJECT = Path(__file__).resolve().parent
ROOT = PROJECT.parents[2]
NAME = PROJECT.name
OUT = Path(os.environ.get("PROVER_OUT") or ROOT / "out") / PROJECT.relative_to(ROOT)

MAG = 20
NA = 0.40
WD = 10.4
LENGTH = 37.4  # shoulder to front lip, estimated from the side views
RADIUS = 12.5
EXTENSION = 4.35

# Azimuth, elevation, roll, image width in mm, resolution.
VIEWS = {
    "front": (1, -33, -33, 54, (2304, 2304)),
    "profile": (0, 7, 0, 40, (1920, 2560)),
    "mount": (170, 38, 39, 55, (2304, 2304)),
}
GLASS_REFLECTION = [0.35, 0.62, 0.82]
COATING = [0.009, 0.043, 0.068]
