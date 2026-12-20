"""Common FreeCAD operations for objective models, in mm about the Z axis."""
from math import degrees
import os

import FreeCAD as App
import MeshPart
import Part

from layout import LENGTH, NAME, OUT

V = App.Vector
Z = V(0, 0, 1)
X = V(1, 0, 0)


def turn(*profile):
    """Revolve a closed radial section of (radius, z) stations."""
    points = [V(r, 0, z) for r, z in profile]
    return Part.Face(Part.makePolygon(points + points[:1])).revolve(V(), Z, 360)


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


def wrap(faces, width, height, depth, azimuth, offset, radius=16):
    """Place each glyph tangent to the barrel, then trim to a 12 µm ink layer."""
    bounds = Part.makeCompound(faces).BoundBox
    scale = App.Matrix()
    scale.scale(width/bounds.XLength, height/bounds.YLength, 1)
    bottom, top = -depth-height, -depth+height
    ink = turn((radius, bottom), (radius+0.012, bottom), (radius+0.012, top), (radius, top))
    glyphs = []
    for face in faces:
        dx = face.BoundBox.Center.x
        arc = (dx-bounds.Center.x)*width/bounds.XLength + offset
        face.translate(V(-dx, -bounds.Center.y, 0))
        glyph = face.transformGeometry(scale).extrude(Z*0.65)
        glyph.rotate(V(), X, 90)
        glyph.translate(V(0, 0.5-radius, -depth))
        glyph = glyph.common(ink)
        assert glyph.Solids and glyph.isValid()
        glyph.rotate(V(), Z, azimuth + degrees(arc/radius))
        glyphs.extend(glyph.Solids)
    return Part.makeCompound(glyphs)


def lettering(text, width, height, depth, azimuth=0, bold=False, offset=0, radius=16):
    font = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    wires = Part.makeWireString(text, "/usr/share/fonts/dejavu/", font, 3)
    faces = [Part.makeFace(w, "Part::FaceMakerBullseye") for w in wires if w]
    return wrap(faces, width, height, depth, azimuth, offset, radius)


COLORS = dict(satin="c6c9cc", brass="d3a359", black="25262a", green="128441",
              red="c51e39", yellow="f5c315", emerald="008c65", chrome="d3dbe0",
              glass="405778", matte="0e1016", coating="29294b", ink="18181c")


def build(parts, doc_name, diameter, extension):
    import FreeCADGui as Gui
    Gui.showMainWindow()
    import ImportGui
    doc = App.newDocument(doc_name)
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
    # The 12 µm print can stand proud of the body on both sides.
    assert diameter-0.001 < bounds.YLength < diameter+0.025
    assert abs(bounds.ZMin + LENGTH) < 0.001 and abs(bounds.ZMax - extension) < 0.001
    print("Verified", solids, "solids;", bounds)
    App.closeDocument(doc.Name)


def run(parts, doc_name, diameter, extension):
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
        build(parts, doc_name, diameter, extension)
    except Exception:
        traceback.print_exc()
        os._exit(1)
    sys.stdout.flush()
    os._exit(0)
