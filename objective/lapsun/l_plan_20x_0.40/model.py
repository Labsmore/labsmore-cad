"""LapSun L Plan 20X exterior. Shoulder at Z=0, specimen towards negative Z."""
import Part

from layout import EXTENSION, LENGTH, MAG, NA, RADIUS, WD
from objective_cad import V, Z, glass, lettering, run as export, turn


def rms_mount():
    """Nominal RMS 0.800 inch × 36 TPI; crest and runout are illustrative."""
    pitch = 25.4 / 36
    major = 0.8 * 25.4 / 2
    root = major - 0.38
    blank = turn((8.35, 0), (9.48, 0), (9.48, 0.84), (root, 1.03),
                 (root, 3.57), (9.59, 3.76), (8.5, 3.76), (8.35, 3.61))
    helix = Part.Wire(Part.makeHelix(pitch, 2.83*pitch, root).Edges)
    section = [V(root-0.22, 0, -0.298), V(major, 0, -0.046),
               V(major, 0, 0.046), V(root-0.22, 0, 0.298)]
    thread = helix.makePipeShell([Part.makePolygon(section+section[:1])], True, True)
    thread.translate(V(0, 0, 1.32))
    thread.rotate(V(), Z, 27)
    mount = blank.fuse(thread)
    assert len(mount.Solids) == 1 and mount.Volume > blank.Volume + 12
    return mount.Solids[0]


def index_band():
    # The side silhouette dips through the middle of the green lacquer.
    a, b = V(11.68, 0, -28.05), V(12.46, 0, -28.05)
    c, d = V(12.46, 0, -29.53), V(11.68, 0, -29.53)
    outline = Part.Wire([Part.makeLine(a, b), Part.Arc(b, V(12.13, 0, -28.79), c).toShape(),
                         Part.makeLine(c, d), Part.makeLine(d, a)])
    return Part.Face(outline).revolve(V(), Z, 360)


def marks(angle):
    """Three lines on opposite sides; the aperture digits are smaller than 20X."""
    def line(text, width, height, depth, offset=0):
        return lettering(text, width, height, depth, angle, bold=True,
                         offset=offset, radius=RADIUS)

    label = line("L Plan", 12.75, 3.19, 9.54)
    power = line(f"{MAG}X/", 9.1, 3.25, 15.3, -3.58)
    aperture = line(f"{NA:.2f}", 6.88, 2.56, 15.65, 4.69)
    distance = line(f"∞/0   WD{WD}", 18.25, 2.22, 20.74)
    return Part.makeCompound(label.Solids + power.Solids + aperture.Solids + distance.Solids)


def parts():
    yield "Shoulder", "chrome", turn(
        (8.4, 0), (11.74, 0), (12.01, -0.23), (12.01, -0.82),
        (11.84, -0.94), (8.4, -0.94))
    yield "Shell", "chrome", turn(
        (8.4, -0.94), (12.28, -0.94), (RADIUS, -1.16), (RADIUS, -28.0),
        (12.46, -28.05), (11.68, -28.05), (11.68, -29.53), (12.46, -29.53),
        (RADIUS, -29.58), (RADIUS, -32.64), (12.45, -32.74), (9.75, -35.34),
        (9.34, -35.34), (9.21, -35.21), (9.21, -32.3), (8.4, -32.3))
    yield "Index", "emerald", index_band()
    yield "RMS", "brass", rms_mount()
    # Recessed rear glass framed by the three concentric black steps.
    yield "RearStop", "matte", turn(
        (2.82, -0.54), (8.33, -0.54), (8.33, 3.76), (9.55, 3.76),
        (9.55, 4.08), (9.28, EXTENSION), (8.41, EXTENSION), (8.03, 3.97),
        (8.03, 3.57), (7.72, 3.37), (6.49, 3.37), (6.34, 3.22),
        (6.34, 2.58), (5.31, 2.58), (5.16, 2.43), (5.16, 1.79),
        (4.15, 1.79), (4.0, 1.64), (4, 1.08), (2.82, 1.08))
    yield "RearGlass", "glass", glass(2.8, 0.16, 0.68, -0.59)
    yield "RearCoating", "coating", glass(2.88, -3.1, 0.7, -3.5)

    z = -LENGTH
    yield "FrontCell", "chrome", turn(
        (6.86, -32.3), (9.13, -32.3), (9.13, z+1.46), (8.61, z+0.94),
        (6.97, z+0.94), (6.86, z+1.05))
    yield "LensSeat", "black", turn(
        (4.58, -32.3), (6.8, -32.3), (6.8, z+0.58), (6.62, z+0.22),
        (6.4, z), (4.82, z), (4.58, z+0.24))
    yield "FrontGlass", "glass", glass(4.56, z+1.12, -0.92, z+2.43)
    # Only the visible glass and a dark bore are represented, not a prescription.
    yield "Bore", "matte", turn(
        (4.35, -32.28), (8.34, -32.28), (8.34, -0.62),
        (3.01, -0.62), (3.01, -12), (3.65, -12), (3.65, -24), (4.35, -24))
    yield "FrontCoating", "coating", glass(4.28, -29.84, -1.34, -29.56)
    yield "Legend", "ink", marks(0)
    yield "ReverseLegend", "ink", marks(180)


def run():
    export(parts, "LPlan20", diameter=2*RADIUS, extension=EXTENSION)
