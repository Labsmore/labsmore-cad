"""Shared Mitutoyo M Plan Apo turning, marking and export operations.

Millimetres, shoulder at Z=0, specimen at negative Z. Contours, print and
glass are visual estimates, not production drawings or an optical prescription.
"""
from math import cos, sin, pi, degrees
import os

import FreeCAD as App
import Part
import MeshPart

from layout import NAME, OUT, LENGTH, MAG

V = App.Vector
Z = V(0, 0, 1)
X = V(1, 0, 0)
BARREL = 16
GRIP = 17
FLUTES = 18
PITCH = 25.4 / 36


def turn(*profile):
    """Revolve a closed radial section of (radius, z) stations."""
    points = [V(r, 0, z) for r, z in profile]
    return Part.Face(Part.makePolygon(points + points[:1])).revolve(V(), Z, 360)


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


def glass(radius, edge_z, sag, back_z):
    """Plano-convex stand-in with a true spherical front surface."""
    curvature = (radius*radius + sag*sag)/(2*abs(sag))
    mid_sag = ((curvature**2 - (radius/2)**2)**0.5 - curvature + abs(sag))
    a = V(0, 0, edge_z + sag)
    b = V(radius/2, 0, edge_z + (mid_sag if sag > 0 else -mid_sag))
    c, d, e = V(radius, 0, edge_z), V(radius, 0, back_z), V(0, 0, back_z)
    wire = Part.Wire([Part.Arc(a, b, c).toShape(), Part.makeLine(c, d),
                      Part.makeLine(d, e), Part.makeLine(e, a)])
    return Part.Face(wire).revolve(V(), Z, 360)


def wrap(faces, width, height, depth, azimuth, offset):
    """Place each glyph tangent to the barrel, then trim to a 12 µm ink layer."""
    bounds = Part.makeCompound(faces).BoundBox
    scale = App.Matrix()
    scale.scale(width/bounds.XLength, height/bounds.YLength, 1)
    ink = turn((BARREL, -58), (BARREL+0.012, -58), (BARREL+0.012, -42), (BARREL, -42))
    glyphs = []
    for face in faces:
        dx = face.BoundBox.Center.x
        arc = (dx-bounds.Center.x)*width/bounds.XLength + offset
        face.translate(V(-dx, -bounds.Center.y, 0))
        glyph = face.transformGeometry(scale).extrude(Z*0.65)
        glyph.rotate(V(), X, 90)
        glyph.translate(V(0, -15.5, -depth))
        glyph = glyph.common(ink)
        assert glyph.Solids and glyph.isValid()
        glyph.rotate(V(), Z, azimuth + degrees(arc/BARREL))
        glyphs.extend(glyph.Solids)
    return Part.makeCompound(glyphs)


def lettering(text, width, height, depth, azimuth=0, bold=False, offset=0):
    font = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    wires = Part.makeWireString(text, "/usr/share/fonts/dejavu/", font, 3)
    faces = [Part.makeFace(w, "Part::FaceMakerBullseye") for w in wires if w]
    return wrap(faces, width, height, depth, azimuth, offset)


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


COLORS = dict(satin="c6c9cc", brass="d3a359", black="25262a", green="128441",
              red="c51e39", yellow="f5c315",
              glass="405778", matte="0e1016", coating="29294b", ink="18181c")


def build(parts):
    import FreeCADGui as Gui
    Gui.showMainWindow()
    import ImportGui
    doc = App.newDocument(f"MPlanApo{MAG}")
    doc.Label = NAME
    for directory in ("step", "meshes"):
        (OUT / directory).mkdir(parents=True, exist_ok=True)
    solids = 0
    for name, finish, shape in parts():
        assert shape.isValid() and shape.Solids and shape.Volume > 0, name
        feature = doc.addObject("Part::Feature", name)
        feature.Shape = shape
        feature.addProperty("App::PropertyString", "Finish", "Appearance")
        feature.Finish = finish
        feature.ViewObject.ShapeColor = tuple(c/255 for c in bytes.fromhex(COLORS[finish]))
        feature.ViewObject.Deviation = 0.1
        feature.ViewObject.AngularDeflection = 5
        solids += len(shape.Solids)
        mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.002,
                                     AngularDeflection=0.035, Relative=False)
        mesh.write(str(OUT / "meshes" / f"{finish}-{name}.stl"))
        print(name, len(shape.Solids), "solids,", mesh.CountFacets, "triangles")
    doc.recompute()
    view = Gui.activeDocument().activeView()
    view.viewFront()
    view.fitAll()
    filename = OUT / (NAME + ".FCStd")
    doc.saveAs(str(filename))
    target = OUT / "step" / (NAME + ".step")
    # STEP colors are assigned to solids, not to the compound of a text line.
    exchange = App.newDocument("Exchange")
    for obj in doc.Objects:
        for solid in obj.Shape.Solids:
            part = exchange.addObject("Part::Feature", obj.Name)
            part.Shape = solid
            part.ViewObject.ShapeColor = obj.ViewObject.ShapeColor
    exchange.recompute()
    ImportGui.export(exchange.Objects, str(target))
    App.closeDocument(exchange.Name)
    App.closeDocument(doc.Name)
    doc = App.openDocument(str(filename))
    doc.recompute()
    assert all(o.Shape.isValid() for o in doc.Objects)
    exported = Part.read(str(target))
    assert exported.isValid() and len(exported.Solids) == solids
    assert abs(exported.Volume - sum(o.Shape.Volume for o in doc.Objects)) < 0.01
    bounds = exported.optimalBoundingBox()
    assert abs(bounds.YLength - 34) < 0.001 and abs(bounds.ZLength - (LENGTH+5)) < 0.001
    print("Verified", solids, "solids;", bounds)
    App.closeDocument(doc.Name)


def run(parts):
    import FreeCADGui
    from PySide import QtCore, QtWidgets
    import traceback
    import sys
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

    def modal_check():
        widget = app.activeModalWidget()
        if widget and widget.objectName() == "Gui__Dialog__DlgVersionMigrator":
            widget.reject()
        elif widget:
            print("FreeCAD needs interaction:", widget.windowTitle(), flush=True)
            os._exit(1)

    timer = QtCore.QTimer()
    timer.timeout.connect(modal_check)
    timer.start(500)
    try:
        build(parts)
    except Exception:
        traceback.print_exc()
        os._exit(1)
    sys.stdout.flush()
    os._exit(0)
