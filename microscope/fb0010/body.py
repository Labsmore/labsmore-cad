"""FB0010 exterior in mm. The objective shoulder is Z=0, mounting face toward +Y.

The two thread roots are part of the turned profiles. Their helical ridges
are added by the caller. Dimensions of the fold and collar stack are estimates
from the photographs, using the mounting pattern and chassis as references.
"""
from math import cos, pi, sin, sqrt

import FreeCAD as App
import Part
from objective_cad import threaded, turn as _turn

BODY_WIDTH = 46.5
CAMERA_Z = 157.75
INLET_X = 55.0
INLET_Z = 89.0
INLET_D = 11.1  # Estimated clearance for the Ø11 stem.
COUNTERBORE_D = 14.1  # Houses the LED collar below the broad mating face.
INLET_R = 15.0  # Both black barrels appear flush in the assembled close-up.

V = App.Vector
X, Y, Z = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)
BLOCK_TOP = 39.5
PORT_Z = 21.5


def _face(points):
    return Part.Face(Part.makePolygon(points + points[:1]))


def _place(shape, origin, direction=Z):
    shape.Placement = App.Placement(origin, App.Rotation(Z, direction))
    return shape


def _drill(r, depth, lip):
    """Blind drill with a conical point and a 45 degree break at the mouth."""
    return _turn((0, -depth - 0.6*r), (r, -depth), (r, -lip),
                 (r + lip, 0), (r + lip, 1.5), (0, 1.5))


def _socket(r, length):
    """Grub screw with bevels and a recessed hex drive. Local top face at zero."""
    blank = _turn((0, -length), (0.72*r, -length), (r, 0.28*r-length),
                  (r, -0.16*r), (0.84*r, 0), (0, 0))
    key = _face([V(0.59*r*cos(i*pi/3), 0.59*r*sin(i*pi/3), -0.85*r)
                 for i in range(6)])
    return blank.cut(key.extrude(Z * (1.1*r)))


def _locks(shell, name, finish, radius, z, angles, *, x=0, size=1.4, rise=-0.18):
    """Drill and populate a row of radial locking screws on a cylindrical land."""
    holes, screws = [], []
    screw = _socket(size, 3.0)
    hole = _drill(size + 0.08, 3.5, 0.20)
    for i, angle in enumerate(angles, 1):
        a = angle*pi/180
        normal = V(cos(a), sin(a), 0)
        p = V(x, 0, z) + normal*radius
        holes.append(_place(hole.copy(), p, normal))
        screws.append((name + str(i), finish,
                       _place(screw.copy(), p + normal*rise, normal)))
    return shell.cut(tuple(holes)), screws


def _chassis():
    half = BODY_WIDTH/2
    block = Part.makeBox(BODY_WIDTH, BODY_WIDTH, 66.5, V(-half, -half, 43))
    block = block.makeFillet(5.5, [e for e in block.Edges if e.BoundBox.ZLength > 66])
    rims = [e for e in block.Edges if e.BoundBox.ZLength < 0.001]
    block = block.makeChamfer(0.24, rims)
    # Assumed M4 × 0.7. Cut all six holes with copies of one helical tool.
    core = Part.makeCylinder(1.67, 10, V(0, 0, -1))
    tap = threaded(core, 0.7, 0.89, 8.45, 2, 1.61)
    tap = tap.fuse(Part.makeCone(2.31, 1.67, 0.64, V(0, 0, -0.1)))
    holes = [_place(tap.copy(), V(x, half, z), -Y)
             for x in (-13.5, 13.5) for z in (49.25, 76.25, 103.25)]
    return block.cut(tuple(holes))


def _splitter():
    # The thin shoulder at the chassis and the objective-side axial lock
    # are visible even in end view. Leave the M26 root uninterrupted to 7 mm.
    shell = _turn((19.75, 0), (20, 0.25), (20, 42.15), (19.75, 42.4),
                  (18.9, 42.4), (18.9, 42.75), (19.55, 42.75), (19.55, 43),
                  (0, 43), (0, 38), (10.5, 38), (10.5, 35), (15.5, 35),
                  (15.5, 7), (13.04, 7), (13.04, 0.35), (13.39, 0))
    port = Part.makeCylinder(6.6, 24, V(0, 0, PORT_Z), X)
    p = V(18, 0, 0)
    shell = shell.cut((port, _place(_drill(1.28, 4.2, 0.18), p, -Z)))
    shell, screws = _locks(shell, "SplitterLock", "graphite", 20, 39.95,
                           (60, 180, 300), size=1.32)
    yield "BeamSplitter", "anodized", shell
    yield "ObjectiveLock", "graphite", _place(_socket(1.2, 3), p + Z*0.15, -Z)
    yield from screws

    # Fish-mouth the side boss against the cylindrical housing. The short
    # neck behind the collar is visible as a dark circular parting line.
    boss = _turn((15.25, 10), (15.25, 26.1), (15, 26.35),
                 (13.95, 26.35), (13.95, 27.1), (6.6, 27.1), (6.6, 10))
    boss = _place(boss, V(0, 0, PORT_Z), X)
    yield "PortBoss", "black", boss.cut(Part.makeCylinder(20, 43))
    collar = _turn((15.15, 27.1), (15.5, 27.45), (15.5, 34.05),
                   (15.2, 34.35), (14.6, 34.35), (14.6, 34.75),
                   (15.6, 34.75), (15.6, 35), (6.6, 35), (6.6, 27.1))
    yield "PortCollar", "anodized", _place(collar, V(0, 0, PORT_Z), X)


def _cross_head():
    """Flush cross-recess screw in the diagonal face of the elbow."""
    head = _turn((0, -1.7), (0.95, -1.7), (0.95, -1.05),
                 (1.82, -0.18), (1.82, -0.07), (1.70, 0), (0, 0))
    arm = [(1.16, 0.24), (0.42, 0.24), (0.24, 0.42), (0.24, 1.16)]
    points = []
    for i in range(4):
        points.extend(V(x, y, -0.7) for x, y in arm)
        arm = [(-y, x) for x, y in arm]
    return head.cut(_face(points).extrude(Z))


def _elbow():
    # The diagonal plate ends flush with both the bottom and outer side.
    # In XZ its outer face lies on x-z=41. Plate thickness is normal to it.
    outer = INLET_X + 20
    line = outer - 34
    joint = line - 2*sqrt(2)

    def prism(profile):
        raw = _face([V(x, -18, z) for x, z in profile]).extrude(Y*36)
        return raw.makeChamfer(0.16, raw.Edges)

    block = prism([(35, 4), (joint+4, 4), (outer, outer-joint),
                   (outer, BLOCK_TOP), (35, BLOCK_TOP)])
    yield "IlluminationBlock", "black", block
    plate = prism([(joint+4, 4), (line+4, 4), (outer, 34), (outer, outer-joint)])
    normal = V(1, 0, -1)/sqrt(2)
    countersink = _turn((0, -3), (1.06, -3), (1.06, -1.12),
                        (1.97, -0.21), (1.97, 0.5), (0, 0.5))
    screw = _cross_head()
    holes = []
    for i, (z, y) in enumerate(((6.2, -15), (6.2, 15), (31.8, -15), (31.8, 15)), 1):
        p = V(line + z, y, z)
        holes.append(_place(countersink.copy(), p, normal))
        yield "PlateScrew" + str(i), "graphite", _place(screw.copy(), p-normal*0.08, normal)
    yield "DiagonalPlate", "matte", plate.cut(tuple(holes))


def _flute(blank, count, radius, tool_radius, depth, bottom, height):
    """Gang-cut longitudinal round flutes into an already bevelled turning.

    Rotate the cutters with the pattern so their surface seams stay outside
    the stock. Cutting the bevels too produces the scalloped rim of the grip.
    """
    tool = Part.makeCylinder(tool_radius, height + 2,
                             V(radius + tool_radius - depth, 0, bottom-1))
    tools = []
    for i in range(count):
        cutter = tool.copy()
        cutter.rotate(V(), Z, (i+0.5)*360/count)
        tools.append(cutter)
    return blank.cut(tuple(tools))


def _inlet():
    foot = _turn((13.1, BLOCK_TOP), (13.1, 39.9), (13.65, 39.9),
                 (13.9, 40.15), (13.9, 52.6), (13.65, 52.85),
                 (12.8, 52.85), (12.8, 53), (0, 53), (0, BLOCK_TOP))
    yield "InletBase", "black", _place(foot, X*INLET_X)
    ring = _turn((14.65, 53), (15, 53.35), (15, 64.15), (14.65, 64.5),
                 (0, 64.5), (0, 53))
    ring = _flute(ring, 32, 15, 0.68, 0.28, 53, 11.5)
    yield "InletAdjustment", "satin", _place(ring, X*INLET_X)

    # The broad receiver and LED faces meet. Allow the entire collar and
    # stem to enter without either bottoming out in the stepped recess.
    t, outer = INLET_Z, INLET_R
    r, c = INLET_D/2, COUNTERBORE_D/2
    barrel = _turn((14.5, 64.5), (14.5, 64.65), (14.85, 64.65), (outer, 64.8),
                   (outer, t-0.18), (outer-0.18, t), (c+0.25, t), (c, t-0.25),
                   (c, t-7.25), (r+0.2, t-7.25), (r, t-7.45),
                   (r, t-20.5), (r-0.3, t-20.8), (0, t-20.8), (0, 64.5))
    barrel, screws = _locks(_place(barrel, X*INLET_X), "InletLock", "oxide",
                            outer, t-3, (-150, -30, 90), x=INLET_X, size=1.25)
    yield "InletBarrel", "black", barrel
    yield from screws


def _camera():
    # Station heights of the moving parts are referred to the camera flange.
    t = CAMERA_Z
    lower = t - 28.5
    tube = _turn((17.65, 109.5), (17.65, 110), (18.3, 110), (18.5, 110.2),
                 (18.5, lower-0.85), (18.25, lower-0.6), (16.9, lower-0.6),
                 (16.9, lower), (0, lower), (0, 109.5))
    yield "CameraTube", "anodized", tube

    # Narrow smooth lands on either side of the milled focusing grip.
    grip = _turn((18.1, lower), (18.4, lower+0.3), (18.4, t-24),
                 (19.65, t-22.75), (19.65, t-11.45), (18.4, t-10.2),
                 (18.4, t-6.45), (18.2, t-6.25), (0, t-6.25), (0, lower))
    grip = _flute(grip, 36, 19.65, 1.85, 0.84, t-24, 13.8)
    # Single round pin-spanner hole interrupting the flutes.
    radial = V(cos(140*pi/180), sin(140*pi/180), 0)
    grip = grip.cut(_place(_drill(2.22, 5.5, 0.18), Z*(t-17.1) + radial*19.65, radial))
    grip, bottom = _locks(grip, "LowerFocusLock", "graphite", 18.4, lower+2.35,
                          (-32,), size=1.18)
    grip, top = _locks(grip, "UpperFocusLock", "graphite", 18.4, t-8.45,
                       (-32,), size=1.18)
    yield "FocusGrip", "black", grip
    yield from bottom
    yield from top

    flange = _turn((18.15, t-6.25), (18.55, t-5.85), (18.55, t-0.25),
                   (18.3, t), (6.25, t), (6.25, t-1.1), (7.45, t-1.1),
                   (7.45, t-3.2), (8.6, t-3.2), (8.6, t-5.5), (0, t-5.5), (0, t-6.25))
    flange, screws = _locks(flange, "FlangeLock", "satin", 18.55, t-3,
                            (78, 198, 318), size=1.38, rise=0.55)
    yield "CameraFlange", "anodized", flange
    yield from screws

    # Shallow face recess and concentric steps in the flared camera throat.
    # Keep all relief on the inside of the 12.24 mm male thread root.
    profile = [(12.24, t), (12.24, t+3.85), (12.09, t+4), (11.6, t+4),
               (11.6, t+3.55), (10.72, t+3.55), (10.72, t+3.93), (10.65, t+4)]
    for i in range(8):
        r, h = 10.25 - 0.5*i, t + 4 - 0.4*i
        profile.extend([(r, h), (r-0.10, h-0.10), (r-0.10, h-0.4)])
    yield "CMount", "black", _turn(*profile, (6.25, t+0.8), (6.25, t))


def parts():
    """Yield (part name, finish, solid) in the objective-shoulder frame."""
    chassis = [("FB0010", "anodized", _chassis())]
    for group in (chassis, _splitter(), _elbow(), _inlet(), _camera()):
        for name, finish, shape in group:
            # OCC cuts can wrap even a single solid in a compound.
            solid, = shape.Solids
            yield name, finish, solid
