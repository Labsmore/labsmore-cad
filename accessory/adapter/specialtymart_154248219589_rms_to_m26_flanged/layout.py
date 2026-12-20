"""specialtymart 154248219589: flanged brass RMS female to M26 male adapter."""
import os
from pathlib import Path

PROJECT = Path(__file__).resolve().parent
ROOT = PROJECT.parents[2]
NAME = PROJECT.name
OUT = Path(os.environ.get("PROVER_OUT") or ROOT / "out") / PROJECT.relative_to(ROOT)

# Z = 0 is the M26 shoulder. The RMS objective seats at -LENGTH.
LENGTH = 2.6
EXTENSION = 5.0
FLANGE_OD = 29.0
MAG = None  # Mechanical adapter, no optical power.
TURNED_BRASS = True

# Reflect a softbox in each of the two flat seating faces.
EXTRA_PANELS = (
    (170, 40, 19, 14, 1.45, (0.93, 0.97, 1)),
    (166, -54, 19, 14, 1.65, (0.93, 0.97, 1)),
)

# Azimuth, elevation, roll, field width (mm), resolution.
VIEWS = {
    "mount": (34, 42, -23, 37.0, (2304, 1920)),
    "front": (147, -55, 19, 37.5, (2304, 2112)),
    "profile": (0, 15, 0, 37.5, (2304, 1440)),
}
