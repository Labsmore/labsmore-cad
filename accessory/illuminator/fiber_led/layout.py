"""Fiber LED source in mm. Z=0 is the stem step. The mating face is at COLLAR_LENGTH."""
import os
from pathlib import Path

PROJECT = Path(__file__).resolve().parent
ROOT = PROJECT.parents[2]
NAME = PROJECT.name
OUT = Path(os.environ.get("PROVER_OUT") or ROOT / "out") / PROJECT.relative_to(ROOT)

# The barrel sits closer to the camera than the tape (apparent OD 31–32).
# Stem and collar appear about 0.36 and 0.46 of the corrected body diameter.
STEM_D = 11.0
STEM_LENGTH = 12.0
COLLAR_D = 14.0
COLLAR_LENGTH = 7.0
BODY_D = 30.0
SEAM_Z = COLLAR_LENGTH + 9.5
FIN_Z = SEAM_Z + 12.0
FIN_COUNT = 6
FIN_GAP = 2.0
FIN_PITCH = FIN_GAP + 1.3
BACK_Z = FIN_Z + FIN_COUNT*FIN_PITCH
HEIGHT = STEM_LENGTH + BACK_Z

MAG = None
LENGTH = STEM_LENGTH
FOCUS_Z = HEIGHT/2 - STEM_LENGTH + 2.3  # Allow for the wider end of the housing.

# Azimuth, elevation, roll, field width (mm), resolution.
VIEWS = {
    "output": (23, -32, 146, 74, (2304, 2304)),
    "side": (12, 3, 180, 56, (1728, 2304)),
    "rear": (-38, 38, 31, 76, (2304, 2304)),
}
EXTRA_PANELS = (
    (-68, 5, 8, 56, 2.1, (0.78, 0.89, 1)),
    (152, 32, 19, 12, 1.1, (0.91, 0.96, 1)),
    (163, -29, 15, 17, 1.3, (0.93, 0.97, 1)),
)
