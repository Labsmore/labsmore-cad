"""Shared Mitutoyo M Plan Apo turning, marking and export operations.

Millimetres, shoulder at Z=0, specimen at negative Z. Contours, print and
glass are visual estimates, not production drawings or an optical prescription.
"""
from math import cos, sin, pi

import Part

from layout import LENGTH, MAG
from objective_cad import V, Z, glass, lettering, run as export, turn, wrap

GRIP = 17
FLUTES = 18
PITCH = 25.4 / 36


def grip(start=22.6):
    collar = turn((14, -38), (16.12, -38), (GRIP, -37.12), (GRIP, -23.48),
                  (16.12, -22.6), (14, -22.6))
    tools = []
    for i in range(FLUTES):
        a = 2*pi*i/FLUTES
        tools.append(Part.makeCylinder(3.25, 17, V(19.72*cos(a), 19.72*sin(a), -39)))
    return collar.cut(tuple(tools)).removeSplitter().translated(V(0, 0, 22.6-start))


def mount():
    # M26 x 36 TPI with a short plain relief at the shoulder.
    base = turn((10.95, 0), (12.45, 0), (12.45, 1.15), (12.62, 1.32),
                (12.62, 4.75), (12.37, 5), (11.18, 5), (10.95, 4.77))
    path = Part.Wire(Part.makeHelix(PITCH, 4.12*PITCH, 12.62).Edges)
    section = [V(12.4, 0, -0.298), V(13, 0, -0.046), V(13, 0, 0.046),
               V(12.4, 0, 0.298)]
    ridge = path.makePipeShell([Part.makePolygon(section + section[:1])], True, True)
    ridge.translate(V(0, 0, 1.685))
    ridge.rotate(V(), Z, 27)  # keep the runout clear of the revolved face seam
    threaded = base.fuse(ridge)
    assert len(threaded.Solids) == 1 and threaded.Volume > base.Volume + 30
    return threaded.Solids[0]


def short_body(start, band, band_width, nose_depth, color):
    """The short objectives have different sleeve stations and nose projections."""
    end = start + 15.4
    lower = band + band_width
    nose = LENGTH - nose_depth
    yield "Barrel", "satin", turn(
        (11, 0), (15.5, 0), (16, -0.5), (16, -start+0.12), (15.88, -start),
        (14, -start), (14, -end), (15.88, -end), (16, -end-0.12),
        (16, -band+0.07), (15.93, -band), (15.7, -band), (15.7, -lower),
        (15.93, -lower), (16, -lower-0.07), (16, -nose+0.85), (15.15, -nose),
        (12.82, -nose), (12.65, -nose+0.17), (12.65, -nose+3.5), (11, -nose+3.5))
    yield "Grip", "satin", grip(start)
    yield "Index", color, turn((15.7, -band), (15.89, -band), (15.96, -band-0.07),
                               (15.96, -lower+0.07), (15.89, -lower), (15.7, -lower))
    yield "Mount", "brass", mount()


def rear_cell(rim, clear, hole_x, hole_y, hole_radius):
    """Inset rear stop, two adjusting holes and recessed exit glass."""
    yield "Seat", rim, turn((9.2, 2.86), (10.95, 2.86), (10.95, 4.77),
                            (10.79, 4.93), (9.42, 4.93), (9.2, 4.71))
    disk = turn((clear, 2.9), (9.18, 2.9), (9.18, 4.48), (9.07, 4.59),
                (clear+1.15, 4.59), (clear, 3.71))
    for sign in (-1, 1):
        disk = disk.cut(Part.makeCylinder(hole_radius, 2, V(sign*hole_x, sign*hole_y, 2.8)))
    yield "Aperture", "black", disk
    yield "RearGlass", "glass", glass(clear-0.02, 3.23, 0.82, 2.3)
    yield "RearCoating", "coating", glass(5.25, -0.28, 1.04, -0.89)


def baffles():
    # A stepped, blackened bore instead of an invented optical prescription.
    z = -LENGTH
    yield "InnerSleeve", "matte", turn(
        (8.5, z+5.8), (10.37, z+5.8), (10.37, 2.26), (5.4, 2.26),
        (5.4, -2), (6, -3), (6, z+14), (6.6, z+14), (6.6, z+12),
        (7.25, z+12), (7.25, z+10), (8.5, z+10))
    yield "InnerGlass", "coating", glass(8.45, z+9.9, -2.98, z+9.95)


def maker(azimuth=189, depth=46.05):
    # The factory mark has a split diagonal in the capital M.
    strokes = [[(0, 0), (0, 3), (0.65, 3), (1.48, 1.08), (2.30, 3),
                (2.48, 3), (1.2, 0), (0.57, 1.56), (0.57, 0)],
               [(1.42, 0), (2.69, 3), (3.12, 3), (3.12, 0), (2.55, 0),
                (2.55, 1.73), (1.74, 0)]]
    faces = [Part.Face(Part.makePolygon([V(x, y, 0) for x, y in s+s[:1]])) for s in strokes]
    initial = wrap(faces, 3.32, 3.13, depth, azimuth, -6.32)
    rest = lettering("itutoyo", 12.32, 3.94, depth+0.405, azimuth, bold=True, offset=1.8)
    return Part.makeCompound(initial.Solids + rest.Solids)


def classic_print(mag, na, part_number, serial):
    yield "Magnification", "ink", lettering(f"M Plan Apo {mag}", 30.6, 2.95, 45.31, bold=True)
    yield "NumericalAperture", "ink", lettering(na, 5.5, 1.83, 48.13)
    yield "Infinity", "ink", lettering("∞ / 0   f = 200", 22.6, 2.04, 50.61)
    yield "PartNumber", "ink", lettering(part_number, 14.5, 1.86, 47.5, 107)
    yield "Serial", "ink", lettering(serial, 9.5, 2.02, 51.0, 107)
    yield "Maker", "ink", maker()
    yield "Origin", "ink", lettering("MADE IN JAPAN", 13.2, 1.39, 49.72, 189)


def run(parts):
    export(parts, f"MPlanApo{MAG}", diameter=34, extension=5)
