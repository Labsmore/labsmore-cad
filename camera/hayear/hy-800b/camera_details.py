"""Visible HY-800B socket and side printing. All dimensions are in mm."""

import FreeCAD as App
import Part
from math import cos, radians, sin
from os.path import isfile

V = App.Vector
_FONT_DIR = "/usr/share/fonts/dejavu/"
_FONT = "DejaVuSans-Bold.ttf"
if not isfile(_FONT_DIR + _FONT):
    _FONT_DIR = "/usr/share/fonts/truetype/dejavu/"

_TONGUE_ROOT = 9.38
_SHELL_BACK = 9.8


def _polygon(points):
    return Part.Face(Part.makePolygon(points + [points[0]]))


# Socket coordinates are relative to the centre of the case opening, +Y inward.
def _rounded(width, height, front, back, radius):
    box = Part.makeBox(width, back - front, height, V(-width/2, front, -height/2))
    return box.makeFillet(radius, [e for e in box.Edges if e.BoundBox.YLength > 0.01])


def _opening(right, front, back):
    """Mirror the right edge of an aperture, listed from bottom to top."""
    profile = right + [(-x, z) for x, z in reversed(right)]
    face = _polygon([V(x, front, z) for x, z in profile])
    return face.extrude(V(0, back - front, 0))


def _front_edges(shape, depth):
    return [e for e in shape.Edges if e.BoundBox.YMax < depth + 1e-5]


def _pocket(front):
    return _rounded(12.8, 13.4, front, 10.2, 1.0)


def usb_cut(half, usb_z):
    """Solid cutter with 1 mm of overrun outside the housing."""
    tool = _pocket(-1)
    tool.translate(V(0, -half, usb_z))
    return tool


def _tongue(width, bottom, top, front):
    nose = Part.makeBox(width, _TONGUE_ROOT - front, top - bottom, V(-width/2, front, bottom))
    return nose.makeChamfer(0.22, _front_edges(nose, front))


def _contact(x, z, width, rise):
    # Each formed strip sits on a tongue and bends up into its rear slot.
    path = [(2.2, 0), (_SHELL_BACK, 0), (_SHELL_BACK, 1), (8.6, 1), (6.0, 0.38),
            (4.9, 0.55), (3.7, 0.38)]
    side = _polygon([V(x - width/2, y, z + h*rise) for y, h in path])
    return side.extrude(V(width, 0, 0))


def usb_parts(half, usb_z):
    """Yield the recessed USB 3.0 Standard-B receptacle by finish."""
    outer = _rounded(12.1, 12.4, 0.4, _SHELL_BACK, 0.65)
    recess = _pocket(0.22).cut(_rounded(12.1, 12.4, 0, _SHELL_BACK, 0.65))
    liner = _rounded(11.5, 11.8, 0.78, _SHELL_BACK, 0.35)

    # Rolled lip, folded side tabs and the split in the lower return.
    lip = [(4.75, -5.66), (5.08, -5.33), (5.08, -4.45), (4.60, -4.23),
           (5.08, -4.01), (5.08, -0.25), (4.60, -0.03), (4.60, 1.24),
           (3.52, 2.32), (3.52, 5.66)]
    shell = outer.cut(_opening(lip, 0, 1))
    shell = shell.makeFillet(0.10, _front_edges(shell, 0.4)).cut(liner)
    for x, z in [(0, -6.5), (-3.18, 5.5), (3.18, 5.5)]:
        shell = shell.cut(Part.makeBox(0.07, 1.2, 1, V(x - 0.035, 0, z)))

    # USB-IF Standard-B opening, 45 degree shoulders and two staggered noses.
    mouth = [(4.225, -5.40), (4.225, 0.91), (3.295, 1.84), (3.295, 5.40)]
    blue = liner.cut(_opening(mouth, 0, _TONGUE_ROOT))
    blue = blue.makeChamfer(0.12, _front_edges(blue, 0.78))
    blue = blue.fuse(_tongue(5.60, -3.10, 0.08, 1.0))
    blue = blue.fuse(_tongue(5.59, 3.80, 5.30, 1.4))

    contacts, slots = [], []
    for xs, z, width, rise in [((-1.25, 1.25), 0.08, 0.64, 0.55),
                               ((-1.25, 1.25), -3.10, 0.64, -0.55),
                               ((-2, -1, 0, 1, 2), 3.80, 0.36, -0.34)]:
        for x in xs:
            contacts.append(_contact(x, z, width, rise))
            height = abs(rise) + 0.24
            corner = V(x - width/2 - 0.10, _TONGUE_ROOT - 0.05, z if rise > 0 else z - height)
            slots.append(Part.makeBox(width + 0.20, 0.6, height, corner))
    blue = blue.cut(Part.makeCompound(slots))

    for name, finish, shape in [("USBRecess", "matte", recess),
                                ("USB", "chrome", shell),
                                ("USBInsulator", "blue", blue),
                                ("USBContacts", "brass", Part.makeCompound(contacts))]:
        shape.translate(V(0, -half, usb_z))
        yield name, finish, shape


def _text(string, left, bottom, width):
    # Fit the actual ink bounds, including descenders, independently of font units.
    glyphs = Part.makeWireString(string, _FONT_DIR, _FONT, 10, 0)
    ink = Part.makeCompound([Part.makeFace(w, "Part::FaceMakerBullseye")
                             for w in glyphs if w])
    ink.scale(width / ink.BoundBox.XLength)
    bounds = ink.BoundBox
    ink.translate(V(left - bounds.XMin, bottom - bounds.YMin, 0))
    return ink


def _c_mark(x, radius, stroke, gap_angle):
    """Open circular stroke for the CE and nested FCC marks."""
    centre = V(x, 4.25, 0)
    angle = radians(gap_angle / 2)

    def arc(r, sign):
        dx, dy = r*cos(angle), sign*r*sin(angle)
        return Part.Arc(centre + V(dx, dy, 0), centre - V(r, 0, 0),
                        centre + V(dx, -dy, 0)).toShape()

    outer, inner = arc(radius, 1), arc(radius - stroke, -1)
    join = Part.makeLine(outer.valueAt(outer.LastParameter), inner.valueAt(inner.FirstParameter))
    end = Part.makeLine(inner.valueAt(inner.LastParameter), outer.valueAt(outer.FirstParameter))
    return Part.Face(Part.Wire([outer, join, inner, end]))


def markings(half, seam_z):
    """Lay out the factory legend in reading order, then map XY to -Y, +Z."""
    lines = [
        ("HAYEAR", 0.15, 13.5, 15.0),
        ("Model:HY-800B", 0, 10.75, 16.45),
        ("8MP USB 4K Camera", 0, 8.75, 21.3),
        ("3840x2160P @25FPS", 0, 6.55, 21.7),
        ("✔", 12.25, 3.35, 3.15),
        ("RoHS", 12.25, 2.25, 3.3),
        ("♻", 17.9, 2.45, 3.6),
        ("MADE IN CHINA", 0, 0, 16.1),
    ]
    faces = [_text(*line) for line in lines]
    bar = _polygon([V(x, y, 0) for x, y in
                    [(2.85, 4.02), (3.96, 4.02), (3.96, 4.48), (2.85, 4.48)]])
    f = _polygon([V(x, y, 0) for x, y in
                  [(6.55, 2.9), (7.18, 2.9), (7.18, 4.0), (8.46, 4.0),
                   (8.46, 4.5), (7.18, 4.5), (7.18, 5.1), (8.35, 5.1),
                   (8.35, 5.6), (6.55, 5.6)]])
    faces.extend([_c_mark(1.85, 1.46, 0.48, 164),
                  _c_mark(4.05, 1.46, 0.48, 164).fuse(bar).removeSplitter(),
                  _c_mark(9.60, 1.32, 0.36, 42).fuse(f).removeSplitter(),
                  _c_mark(9.60, 0.78, 0.34, 48)])
    ink = Part.makeCompound(faces).extrude(V(0, 0, 0.012))
    ink.rotate(V(), V(1, 0, 0), 90)
    ink.rotate(V(), V(0, 0, 1), -90)
    ink.translate(V(-half, 10.85, seam_z + 3))
    yield "FactoryPrint", "white", ink
