"""Photo-based specialtymart 154248219589 brass adapter. Dimensions in mm."""
from math import radians, tan

import Part

from layout import EXTENSION, FLANGE_OD, LENGTH
from objective_cad import V, Z, run as export, turn

RMS_MAJOR = 0.8 * 25.4
RMS_PITCH = 25.4 / 36
M26_PITCH = 25.4 / 36  # Assumed Mitutoyo-style pitch, not specified on the receipt.
RMS_ROOT = RMS_MAJOR/2 + 0.04
M26_ROOT = 13.0 - 0.38


def ridge(pitch, start, end, crest, base, included_angle):
    """Right-hand helix with a flat crest and a base embedded in the turned body."""
    tip = 0.095/2
    foot = tip + abs(base-crest)*tan(radians(included_angle/2))
    assert foot < pitch/2
    section = [V(crest, 0, -tip), V(base, 0, -foot),
               V(base, 0, foot), V(crest, 0, tip)]
    wire = Part.makePolygon(section + section[:1])
    path = Part.Wire(Part.makeHelix(pitch, end-start, crest).Edges)
    thread = path.makePipeShell([wire], True, True)
    if thread.Volume < 0:
        thread.reverse()
    thread.translate(V(0, 0, start))
    thread.rotate(V(), Z, 27)  # Keep the runout clear of the revolved face seam.
    return thread


def adapter():
    r = FLANGE_OD/2
    # Turned flange with broken edges, undercut behind the male thread,
    # and a lead-in to the RMS through-bore at each end.
    blank = turn(
        (10.6, -LENGTH), (r-0.23, -LENGTH), (r, -LENGTH+0.23),
        (r, -0.16), (r-0.16, 0), (12.45, 0), (12.45, 0.76),
        (M26_ROOT, 0.93), (M26_ROOT, EXTENSION-0.16), (12.46, EXTENSION),
        (10.61, EXTENSION), (RMS_ROOT, EXTENSION-0.41), (RMS_ROOT, -LENGTH+0.4))
    male = ridge(M26_PITCH, 1.25, EXTENSION-0.50, 13.0, M26_ROOT-0.08, 60)
    female = ridge(RMS_PITCH, -LENGTH+0.75, EXTENSION-0.79,
                   RMS_MAJOR/2-0.38, RMS_ROOT+0.09, 55)
    threaded = blank.fuse(male)
    ring = threaded.fuse(female)
    # A failed boolean can leave a smooth but otherwise valid blank.
    assert threaded.Volume - blank.Volume > 35
    assert ring.Volume - threaded.Volume > 60
    assert len(ring.Solids) == 1 and ring.isValid()
    return ring.Solids[0]


def parts():
    yield "FlangedAdapter", "brass", adapter()


def run():
    export(parts, "RMS_M26", diameter=FLANGE_OD, extension=EXTENSION)
