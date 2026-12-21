"""3018-PROVer V2 assembly layout. The fixed frame and carriages are estimates."""
import FreeCAD as App
import Part
from interfaces import X, Y, Z, V, box, cylinder, rounded, profile, join, table

BLUE = "2184a7"
EDGE = "185576"
AL = "c3cbd1"
STEEL = "aebbc7"
CHROME = "d3dbe0"
Y_GUIDE_X = (-60, 60)
FRONT_SEAT = 3  # Estimated depth into the 6 mm front plate, from the inside.
FOOT_Y = (60, 135)
MOTOR_LENGTH = {"X": 30, "Y": 30, "Z": 50}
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


def motor(parent, name, pos, axis):
    """Local Z points out from the drive face. The rear Y motor has a blind end."""
    g = group(parent, name, name + " • stepper", pos)
    g.Placement = App.Placement(V(*pos), App.Rotation(Z, axis))
    length = MOTOR_LENGTH[name[-1]]

    def housing(z, height, bevel):
        block = box(-21, -21, z, 42, 42, height)
        block = block.makeChamfer(bevel, [e for e in block.Edges if e.BoundBox.ZLength])
        return block.makeFillet(.65, [e for e in block.Edges if e.BoundBox.ZLength])

    part(g, "Laminations", "Laminated stator", housing(8, length-17, 5.5), "202226")
    cap = housing(length-9, 9, 3.3)
    cap = cap.makeFillet(.55, [e for e in cap.Edges if e.BoundBox.ZMin > length-.01])
    cuts = [cylinder(x, y, length-2.6, 3.1, 3) for x in (-15.5, 15.5)
            for y in (-15.5, 15.5)]
    cuts.append(cylinder(0, 0, length-1.9, 4.6, 2))
    part(g, "EndBells", "Cast end bells", [housing(0, 8, 3.3), cap.cut(tuple(cuts))], AL)
    part(g, "ShaftSeal", "Recessed shaft seal", cylinder(0, 0, length-1.9, 4.5, .8), RUBBER)
    part(g, "ShaftEnd", "Rotor shaft", cylinder(0, 0, length-1.1, 2.5,
         .55 if name == "DriveY" else 1.1), CHROME)


def lead_screw(pos, axis, length):
    """Revolved T8 crest and root relief for display only. Pitch 2 mm."""
    points = [(0, 0, 0), (4, 0, 0)]
    for h in range(0, length-1, 2):
        points.extend([(4, 0, h+.38), (3.3, 0, h+.7), (3.3, 0, h+1.3), (4, 0, h+1.62)])
    points.extend([(4, 0, length), (0, 0, length), (0, 0, 0)])
    solid = Part.Face(Part.makePolygon([V(*p) for p in points])).revolve(V(), Z)
    solid.Placement = App.Placement(V(*pos), App.Rotation(Z, axis))
    return solid


def upright(x, home):
    """Side plate, swept shoulder at front, straight rear edge and radiused crown."""
    ya = SEAT + X_DEPTH
    crown = home + 78
    outline = [(x, 50, 0), (x, 145, 0), (x, 145, crown),
               (x, 82, crown), (x, 82, 76), (x, 50, 47)]
    cheek = profile(outline, X*6)
    for r, corners in [(9, outline[3:]), (3, outline[:2]), (1.5, outline[2:3])]:
        edges = [e for e in cheek.Edges if e.BoundBox.XLength > 5.9 and
                 any((e.CenterOfMass-V(*pt)-3*X).Length < .01 for pt in corners)]
        cheek = cheek.makeFillet(r, edges)
    cuts = [cylinder(x-1, ya, home+z, 2.7, 8, X) for z in X_LEVELS]
    cuts.append(cylinder(x-1, ya, home+18, 4.65, 8, X))
    cuts.extend(cylinder(x-1, SEAT+84, home+h+offset, 2.7, 8, X)
                for h, offset in zip(X_LEVELS, (-10, 10)))
    cuts.extend(cylinder(x-1, y, z, 2.7, 8, X)
                for y in FOOT_Y for z in (10, 30))
    if x > 0:
        cuts.append(cylinder(x-1, STOP_Y, STOP_Z, 11.2, 8, X))
    else:
        cuts.extend(cylinder(x-1, ya+11, home+18+h, 1.3, 8, X) for h in (-10, 10))
    return cheek.cut(tuple(cuts))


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
        if y < 0:
            # Outside is uninterrupted at the shafts. Internal retention is unknown.
            holes = [cylinder(x, y+6-FRONT_SEAT, 26, 6, FRONT_SEAT+1, Y) for x in Y_GUIDE_X]
        else:
            holes = [cylinder(x, y-1, 26, 2.7, 8, Y) for x in Y_GUIDE_X]
        holes.append(cylinder(0, y-1, 20, 4, 8, Y))
        holes.extend(cylinder(x, y-1, z, 2.7, 8, Y) for x in (10-HALF, HALF-10)
                     for z in (10, 30))
        blank = box(-HALF, y, 0, 2*HALF, 6, 40)
        blank = blank.makeFillet(.75, [e for e in blank.Edges if e.BoundBox.XLength])
        holes.extend(cylinder(-HALF-1, y if y < 0 else y+6, h, .55, 2*HALF+2, X)
                     for h in (2.2, 4.1, 36, 37.8))
        face = blank.cut(tuple(holes))
        part(g, "EndPlate", "Front plate" if y < 0 else "Rear plate", face, BLUE)
    part(g, "Feet", "Elastomer feet", [cylinder(x, y, -6, 9, 6)
         for x in (10-HALF, HALF-10) for y in (-176, 176)], RUBBER)
    part(g, "YGuides", "Y • guide shafts", [
        cylinder(x, -190-FRONT_SEAT, 26, 6, 380+FRONT_SEAT, Y) for x in Y_GUIDE_X],
        STEEL, "Rear bolts visible • blind front seats and depth estimated")
    part(g, "YScrew", "Y • lead screw", lead_screw((0, -200, 20), Y, 396), STEEL)
    motor(g, "DriveY", (0, 196, 20), Y)

    # Bridge plates sit outside the two side profiles. The X bearing block
    # traverses between their inside faces, not through the extrusions.
    ya = SEAT + X_DEPTH
    cheeks = [upright(x, home) for x in (-HALF-6, HALF)]
    part(g, "XShaftRim", "X • recessed support ring", cylinder(-HALF-6, ya, home+18, 4.6, 5.8, X)
         .cut(cylinder(-HALF-7, ya, home+18, 4.05, 8, X)), RUBBER)
    part(g, "Uprights", "Gantry • side cheeks", cheeks, BLUE)
    beam = extrusion(2*HALF)
    beam.rotate(V(), Z, -90)
    part(g, "Bridge", "Gantry • crossmembers", [
        beam.translated(V(-HALF, SEAT+84, home+h)) for h in X_LEVELS], AL)
    part(g, "XGuides", "X • Ø10 shafts / 69 centres", [cylinder(-HALF, ya, home+h, 5, 2*HALF, X)
         for h in X_LEVELS], STEEL, UPGRADE)
    part(g, "XScrew", "X • T8 lead screw", lead_screw((-HALF-6, ya, home+18), X, 2*HALF+12), STEEL)
    motor(g, "DriveX", (HALF+6, ya, home+18), X)
    return g


def bed(doc, refs):
    g = group(doc, "SaddleY", "02   Y  /  moving table")
    g.setExpression("Placement.Base.y", "(90 - Controls.TravelY) * 1 mm")
    blocks = []
    for x in Y_GUIDE_X:
        for y in (-90, 55):
            b = box(x-15, y, 12, 30, 35, DECK-12)
            blocks.append(b.cut(cylinder(x, y-1, 26, 6, 37, Y)))
    part(g, "YBearings", "Y • pillow blocks", blocks, BLUE)
    part(g, "YNut", "Y • drive nut", box(-13, -16, 14, 26, 32, DECK-14).cut(
        cylinder(0, -17, 20, 4, 34, Y)), BRASS)
    part(g, "PhotoBed", "300 × 180 × 6  •  V2 estimate", table(300, 180, 6, photo=True).translated(
        V(-150, -90, DECK)), AL, "6 mm V2 bed; photo boundary; 30-hole core from plate r1",
        "Controls.TableSize == 0")
    part(g, "PlateR1", "350 × 250  •  plate r1", refs["PlateR1"].translated(
        V(-175, -125, DECK)), AL, "prover2_plate_r1.SLDPRT", "Controls.TableSize == 1")
    return g


def bearing_rings(parent, axis, seats):
    """Metal outer races and inset rubber wipers. Seats carry local outward normals."""
    races, seals = [], []
    for center, normal in seats:
        def annulus(outer, inner, inset):
            return Part.makeCylinder(outer, 2-inset, center-normal*2, normal).cut(
                Part.makeCylinder(inner, 3, center-normal*2.5, normal))
        races.append(annulus(9.5, 8.55, .1))
        seals.append(annulus(8.55, 5, .24))
    part(parent, axis+"Races", axis+" • bearing rims", races, CHROME)
    part(parent, axis+"Wipers", axis+" • annular seals", seals, RUBBER)


def x_carriage(xg):
    # Extruded web with open bays between the two round bearing housings.
    ribs = [box(-34, y, -16.5, 68, w, 69) for y,w in ((41, 3), (56.2, 2), (70, 2))]
    block = join(ribs + [cylinder(-34, X_DEPTH, h, 15, 68, X) for h in X_LEVELS] +
                 [cylinder(-34, X_DEPTH, 18, 11, 68, X),
                  box(-34, 42, 52.5, 68, 12, 15.5), box(-34, 42, -32, 68, 12, 15.5)])
    cuts = [cylinder(-35, X_DEPTH, 18, 4.1, 70, X),
            cylinder(-35, X_DEPTH, 18, 10.25, 6, X)]
    seats = []
    for h in X_LEVELS:
        cuts.append(cylinder(-35, X_DEPTH, h, 5.05, 70, X))
        cuts.append(cylinder(-35, 47.8, h+(12 if h > 0 else -12), 2.75, 70, X))
        for side in (-1, 1):
            seats.append((V(side*34, X_DEPTH, h), side*X))
            cuts.append(cylinder(side*32, X_DEPTH, h, 9.5, 3, side*X))
    part(xg, "BearingX", "X • ribbed guide block", block.cut(tuple(cuts)), BLUE, UPGRADE)
    bearing_rings(xg, "X", seats)
    flange = cylinder(-32, X_DEPTH, 18, 10, 3, X)
    part(xg, "XNut", "X • brass nut flange",
         flange.cut(cylinder(-33, X_DEPTH, 18, 4.1, 5, X)), BRASS)


def z_drive(xg):
    plates = []
    for z in (-42, 68):
        plate = rounded(-34, 1, z, 68, 53, 10, 1)
        # Side profile sweeps down from the plate into the bearing housing.
        a, b = (z, z+10) if z > 0 else (z+10, z)
        wedge = profile([(-35, 43, b), (-35, 55, b), (-35, 55, a)], X*70)
        cuts = [wedge, cylinder(0, 19, z-1, 10.5 if z > 0 else 4.1, 12)]
        cuts.extend(cylinder(x, 19, z-1, 5.05, 12) for x in (-23, 23))
        cuts.extend(cylinder(x, y, z-1, 1.55, 12) for x in (-23, 23) for y in (7, 31))
        if z > 0:
            cuts.extend(box(-35, y, z-.1, 70, 6, 2.1) for y in (6, 33))
        plates.append(plate.cut(tuple(cuts)))
    part(xg, "ZCaps", "Z • relieved end plates", plates, BLUE, UPGRADE)
    part(xg, "ZGuides", "Z • guide shafts", [cylinder(x, 19, -42, 5, 120)
         for x in (-23, 23)], STEEL)
    part(xg, "ZScrew", "Z • T8 lead screw", lead_screw((0, 19, -40), Z, 110), STEEL)
    part(xg, "MotorMount", "Z • nylon spacers",
         [cylinder(x, y, 78, 3.2, 18) for x in (-15.5, 15.5) for y in (3.5, 34.5)], "f1f0e8")
    sleeve = cylinder(0, 19, 70, 7, 26).cut(cylinder(-8, 19, 91, 1.65, 5, X))
    part(xg, "Coupling", "Z • blue shaft coupling", sleeve, "0065b5")
    motor(xg, "DriveZ", (0, 19, 96), Z)


def carriage(doc, home, refs):
    xg = group(doc, "SaddleX", "03   X  /  upgraded Z module", (0, SEAT, home))
    xg.setExpression("Placement.Base.x", "(Controls.TravelX - 142.5) * 1 mm")
    x_carriage(xg)
    z_drive(xg)
    z = group(xg, "SlideZ", "Z  /  interchangeable tooling")
    z.setExpression("Placement.Base.z", "(Controls.TravelZ + 24.75) * 1 mm")
    # The fork is complementary to both local SolidWorks parts. Its guide
    # and screw locations are estimates, not extracted from the tool models.
    body = box(-38, 0, 0, 76, 32, 36)
    body = body.makeFillet(11, [e for e in body.Edges if e.BoundBox.ZLength and e.CenterOfMass.y > 31])
    receiver = join([body,
                     box(-38, -10, 0, 10, 10, 36),
                     box(28, -10, 0, 10, 10, 36), box(-15, -10, 0, 30, 10, 36)])
    drills = [cylinder(x, 19, -1, 5.05, 38) for x in (-23, 23)]
    drills.extend([cylinder(0, 19, -1, 4.1, 38), cylinder(0, 19, 32, 10.25, 5)])
    seats = [(V(x, 19, h), normal) for x in (-23, 23) for h,normal in ((0, -Z), (36, Z))]
    drills.extend(Part.makeCylinder(9.5, 3, c-n*2, n) for c,n in seats)
    bearing_rings(z, "Z", seats)
    part(z, "ZNut", "Z • brass nut flange", cylinder(0, 19, 32, 10, 2.5).cut(
         cylinder(0, 19, 31, 4.1, 4)), BRASS)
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
