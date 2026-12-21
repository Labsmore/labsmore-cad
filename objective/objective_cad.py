"""Common FreeCAD operations for objective models, in mm about the Z axis."""
from math import degrees, sqrt
import os

import FreeCAD as App
import MeshPart
import Part

V = App.Vector
Z = V(0, 0, 1)
X = V(1, 0, 0)


def turn(*profile):
    """Revolve a closed radial section of (radius, z) stations."""
    points = [V(r, 0, z) for r, z in profile]
    return Part.Face(Part.makePolygon(points + points[:1])).revolve(V(), Z, 360)


def threaded(blank, pitch, start, end, crest, base):
    """Fuse a right-hand 60° ridge with truncated crests; base lies inside blank."""
    tip = 0.065*pitch
    foot = tip + abs(base-crest)/sqrt(3)
    assert foot < pitch/2
    points = [V(crest, 0, -tip), V(base, 0, -foot), V(base, 0, foot), V(crest, 0, tip)]
    path = Part.Wire(Part.makeHelix(pitch, end-start, crest).Edges)
    ridge = path.makePipeShell([Part.makePolygon(points + points[:1])], True, True)
    if ridge.Volume < 0:
        ridge.reverse()
    ridge.translate(V(0, 0, start))
    ridge.rotate(V(), Z, 27)
    result = blank.fuse(ridge)
    assert len(result.Solids) == 1 and result.Volume > blank.Volume + 0.5*ridge.Volume
    return result.Solids[0]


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
              anodized="30343b", graphite="40444a", diffuser="c9d6d7",
              oxide="17191c", blue="0065b5", white="e0e6eb",
              glass="405778", matte="0e1016", coating="29294b", ink="18181c")


def build(parts, doc_name, diameter, extension):
    # Assembly builds reuse the geometry and finishes with their own layout.
    from layout import LENGTH, NAME, OUT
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
    verify(filename, target, solids, diameter, -LENGTH, extension)


def verify(filename, target, solids, diameter, z_min, z_max):
    """Check the saved native document and the exported STEP independently."""
    doc = App.openDocument(str(filename))
    doc.recompute()
    assert all(o.Shape.isValid() for o in doc.Objects)
    exported = Part.read(str(target))
    assert exported.isValid() and len(exported.Solids) == solids
    volume = sum(o.Shape.Volume for o in doc.Objects)
    delta = abs(exported.Volume - volume)
    if delta >= 0.01:
        # STEP trims change volume integration at radial bevels. Compare the
        # individual solids in export order: cutting two entire assemblies
        # against one another is very costly for coincident thread flanks.
        assert delta < volume * 1e-5, (volume, exported.Volume)
        native = [s for o in doc.Objects for s in o.Shape.Solids]
        for original, saved in zip(native, exported.Solids, strict=True):
            if abs(original.Volume-saved.Volume) >= max(0.01, original.Volume*1e-5):
                # The HY-800B collar has radial holes crossing a curved wall.
                # If integration disagrees, check for actual missing/added
                # material in just this solid, in both directions.
                for a, b in ((original, saved), (saved, original)):
                    diff = a.cut(b)
                    assert diff.isValid() and not diff.Solids, (a.Volume, b.Volume)
            assert (original.CenterOfMass-saved.CenterOfMass).Length < 0.001
            # GUI documents may already have a coarse display mesh. Measure
            # the exact geometry on both sides of the STEP round trip.
            a, b = original.optimalBoundingBox(False), saved.optimalBoundingBox(False)
            assert all(abs(getattr(a, k)-getattr(b, k)) < 0.001
                       for k in ("XMin", "XMax", "YMin", "YMax", "ZMin", "ZMax")), (a, b)
    bounds = exported.optimalBoundingBox(False)
    # The 12 µm print can stand proud of the body on both sides.
    assert diameter-0.001 < bounds.YLength < diameter+0.025
    assert abs(bounds.ZMin - z_min) < 0.001 and abs(bounds.ZMax - z_max) < 0.001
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
