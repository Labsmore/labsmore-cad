"""Shared source and build paths for CAD, renders and checks."""
import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUTPUT = Path(os.environ.get("PROVER_OUT") or REPO / "out").resolve()
SCOPE = Path("microscope/lip-vm2")
CHASSIS = Path("chassis/genmitsu_3018-prover-v2")
HOLDER = Path("accessory/sample-holder")
NAME = "3018-PROVer-V2-LIP-VM2"
DOC = OUTPUT / SCOPE / (NAME + ".FCStd")
CHECK = OUTPUT / SCOPE / "checks"
