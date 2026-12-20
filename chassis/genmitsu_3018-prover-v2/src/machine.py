"""3018-PROVer V2 assembly layout. The fixed frame and carriages are estimates."""
import FreeCAD as App
import Part
from interfaces import X, Y, Z, V, box, cylinder, rounded, profile, join, table

BLUE = "2184a7"
EDGE = "185576"
AL = "c3cbd1"
STEEL = "86929d"
DARK = "262d37"
RUBBER = "161c23"
BRASS = "b28a48"
GOLD = "e5a333"
DECK = 45  # underside of either bed on its pillow blocks, estimated
BED = DECK + 6
SEAT = 47.25  # distance behind optical axis to the rear of the mating ears
X_LEVELS = (18 - 69/2, 18 + 69/2)
X_DEPTH = 146.2 - 74 - 15  # 74 deep local tool; 15 rear margin from drawing scale
HALF = 181  # estimated inside cheek location including motor-side switch clearance
STOP_Y, STOP_Z = SEAT + X_DEPTH, 96
UPGRADE = "Genmitsu 101-63-SPHV2 guide p.1 • external dimensions; internal relief estimated"


def group(parent, name, label, pos=(0, 0, 0), visible=None):
    g = parent.newObject("App::Part", name) if hasattr(parent, "newObject") else parent.addObject("App::Part", name)
    g.Label = label
    g.Placement = App.Placement(V(*pos), App.Rotation())
    if visible:
        g.setExpression("Visibility", visible)
    return g


def part(parent, name, label, shape, color, basis="Estimated layout", visible=None):
    if isinstance(shape, list):
        shape = Part.makeCompound(shape)
    obj = parent.newObject("Part::Feature", name)
    obj.Label = label
    obj.Shape = shape
    obj.addProperty("App::PropertyString", "Basis", "Provenance")
    obj.Basis = basis
    if visible:
        obj.setExpression("Visibility", visible)
    if App.GuiUp:
        view = obj.ViewObject
        view.ShapeColor = tuple(int(color[i:i+2], 16)/255 for i in (0, 2, 4))
        view.LineColor = (0.10, 0.14, 0.17)
        view.LineWidth = 1.0
        view.Deviation = 0.15
        view.AngularDeflection = 12
    return obj


def motor(parent, name, pos, axis, length=40):
    """42 mm stepper envelope, origin on the inward mounting face."""
    g = group(parent, name, name + " • stepper", pos)
    g.Placement = App.Placement(V(*pos), App.Rotation(Z, axis))
    part(g, "Laminations", "Laminations", rounded(-21, -21, 7, 42, 42, length-14, 4), DARK)
    part(g, "EndBells", "End bells", [rounded(-21, -21, h, 42, 42, 7, 4) for h in (0, length-7)], STEEL)


def extrusion(length):
    """20 x 40 simplified T-slot section. Long direction +Y."""
    s = box(-10, 0, -20, 20, length, 40)
    cuts = []
    for h in (-10, 10):
        cuts.append(cylinder(0, -1, h, 2.1, length+2, Y))
        for side in (-1, 1):
            cuts.extend([box(9*side-2, -1, h-3, 4, length+2, 6),
                         box(6*side-1.1, -1, h-5, 2.2, length+2, 10)])
    for side in (-1, 1):
        cuts.extend([box(-3, -1, 19*side-2, 6, length+2, 4),
                     box(-5, -1, 16*side-1.1, 10, length+2, 2.2)])
    return s.cut(tuple(cuts)).removeSplitter()


def frame(doc, home):
    g = group(doc, "Frame", "01   Frame  /  fixed axes")
    rail = extrusion(380)
    part(g, "Longerons", "20 × 40 side extrusions", [
        rail.translated(V(x, -190, 20)) for x in (10-HALF, HALF-10)], AL)
    for y in (-196, 190):
        holes = [cylinder(x, y-1, 26, 2.7, 8, Y) for x in (-60, 60)]
        holes.append(cylinder(0, y-1, 20, 4, 8, Y))
        holes.extend(cylinder(x, y-1, z, 2.7, 8, Y) for x in (10-HALF, HALF-10)
                     for z in (10, 30))
        face = box(-HALF, y, 0, 2*HALF, 6, 40).cut(tuple(holes))
        part(g, "EndPlate", "Front plate" if y < 0 else "Rear plate", face, BLUE)
    part(g, "Feet", "Elastomer feet", [cylinder(x, y, -6, 9, 6)
         for x in (10-HALF, HALF-10) for y in (-176, 176)], RUBBER)
    part(g, "YGuides", "Y • guide shafts", [cylinder(x, -190, 26, 6, 380, Y)
         for x in (-60, 60)], STEEL)
    part(g, "YScrew", "Y • lead screw", cylinder(0, -200, 20, 4, 396, Y), DARK)
    motor(g, "DriveY", (0, 196, 20), Y)

    # Bridge plates sit outside the two side profiles. The X bearing block
    # traverses between their inside faces, not through the extrusions.
    ya = SEAT + X_DEPTH
    crown = home + 78
    cheeks = []
    for x in (-HALF-6, HALF):
        outline = [(x, 27, 0), (x, 159, 0), (x, 159, 40),
                   (x, 145, 99), (x, 145, crown), (x, 78, crown),
                   (x, 78, 106), (x, 27, 40)]
        cuts = [cylinder(x-1, ya, home+z, 2.7, 8, X) for z in X_LEVELS]
        cuts.append(cylinder(x-1, ya, home+18, 4, 8, X))
        cuts.extend(cylinder(x-1, SEAT+84, home+h+offset, 2.7, 8, X)
                    for h in X_LEVELS for offset in (-10, 10))
        cuts.extend(cylinder(x-1, y, z, 2.7, 8, X)
                    for y in (48, 140) for z in (10, 30))
        if x > 0:
            cuts.append(cylinder(x-1, STOP_Y, STOP_Z, 11.2, 8, X))
        cheeks.append(profile(outline, X*6).cut(tuple(cuts)))
    part(g, "Uprights", "Gantry • side cheeks", cheeks, BLUE)
    beam = extrusion(2*HALF)
    beam.rotate(V(), Z, -90)
    part(g, "Bridge", "Gantry • crossmembers", [
        beam.translated(V(-HALF, SEAT+84, home+h)) for h in X_LEVELS], AL)
    part(g, "XGuides", "X • Ø10 shafts / 69 centres", [cylinder(-HALF, ya, home+h, 5, 2*HALF, X)
         for h in X_LEVELS], STEEL, UPGRADE)
    part(g, "XScrew", "X • T8 lead screw", cylinder(-HALF-6, ya, home+18, 4, 2*HALF+12, X), DARK)
    motor(g, "DriveX", (HALF+6, ya, home+18), X)
    return g


def bed(doc, refs):
    g = group(doc, "SaddleY", "02   Y  /  moving table")
    g.setExpression("Placement.Base.y", "(90 - Controls.TravelY) * 1 mm")
    blocks = []
    for x in (-60, 60):
        for y in (-90, 55):
            b = box(x-15, y, 12, 30, 35, DECK-12)
            blocks.append(b.cut(cylinder(x, y-1, 26, 6, 37, Y)))
    part(g, "YBearings", "Y • pillow blocks", blocks, STEEL)
    part(g, "YNut", "Y • drive nut", box(-13, -16, 14, 26, 32, DECK-14).cut(
        cylinder(0, -17, 20, 4, 34, Y)), BRASS)
    part(g, "PhotoBed", "300 × 180 × 6  •  V2 estimate", table(300, 180, 6, photo=True).translated(
        V(-150, -90, DECK)), AL, "6 mm V2 bed; photo boundary; 30-hole core from plate r1",
        "Controls.TableSize == 0")
    part(g, "PlateR1", "350 × 250  •  plate r1", refs["PlateR1"].translated(
        V(-175, -125, DECK)), AL, "prover2_plate_r1.SLDPRT", "Controls.TableSize == 1")
    return g


def carriage(doc, home, refs):
    xg = group(doc, "SaddleX", "03   X  /  upgraded Z module", (0, SEAT, home))
    xg.setExpression("Placement.Base.x", "(Controls.TravelX - 142.5) * 1 mm")
    xblock = join([box(-34, 34, -42, 68, 10, 120),
                   box(-34, 44, -16.5, 68, 17, 69)] +
                  [cylinder(-34, X_DEPTH, h, 15, 68, X) for h in X_LEVELS] +
                  [cylinder(-34, X_DEPTH, 18, 11, 68, X)])
    bores = [cylinder(-35, X_DEPTH, h, 5, 70, X) for h in X_LEVELS]
    bores.append(cylinder(-35, X_DEPTH, 18, 4, 70, X))
    part(xg, "BearingX", "X • 68 × 120 guide block", xblock.cut(tuple(bores)), EDGE, UPGRADE)
    part(xg, "ZCaps", "Z • end plates", [box(-34, 1, z, 68, 33, 10)
         for z in (-42, 68)], BLUE, UPGRADE)
    part(xg, "ZGuides", "Z • guide shafts", [cylinder(x, 21, -32, 5, 100)
         for x in (-23, 23)], STEEL)
    part(xg, "ZScrew", "Z • T8 lead screw", cylinder(0, 19, -32, 4, 100), DARK)
    part(xg, "MotorMount", "Z • standoffs and coupling",
         [cylinder(x, y, 78, 3, 18) for x in (-15.5, 15.5) for y in (3.5, 34.5)] +
         [cylinder(0, 19, 78, 7, 18)], STEEL)
    motor(xg, "DriveZ", (0, 19, 96), Z, length=50)
    z = group(xg, "SlideZ", "Z  /  interchangeable tooling")
    z.setExpression("Placement.Base.z", "(Controls.TravelZ + 24.75) * 1 mm")
    # The fork is complementary to both local SolidWorks parts. Its guide
    # and screw locations are estimates, not extracted from the tool models.
    receiver = join([box(-38, 0, 0, 76, 32, 36),
                     box(-38, -10, 0, 10, 10, 36),
                     box(28, -10, 0, 10, 10, 36), box(-15, -10, 0, 30, 10, 36)])
    drills = [cylinder(x, 21, -1, 5, 38) for x in (-23, 23)]
    drills.append(cylinder(0, 19, -1, 4, 38))
    drills.extend(cylinder(-39, -5, h, 2.1, 78, X) for h in (5.5, 30.5))
    drills.extend(cylinder(x, -5, h, 3.1, 4, X) for x in (-39, 35) for h in (5.5, 30.5))
    part(z, "Receiver", "Z • two-ear receiver", receiver.cut(tuple(drills)), BLUE,
         "Inferred complementary pocket; verify screw sizes and clearances")
    for key, label, color, mode in [("LipVM2", "LIP-VM2 • static r5", GOLD, 0),
                                     ("Spindle52", "Ø52 mm spindle holder • r2", AL, 1)]:
        tool = refs[key].copy()
        tool.rotate(V(), Z, 180)
        tool.translate(V(37.5, 0, 0))
        part(z, key, label, tool, color, "Reconstructed from local SLDPRT",
             f"Controls.Tool == {mode}")
    return z
