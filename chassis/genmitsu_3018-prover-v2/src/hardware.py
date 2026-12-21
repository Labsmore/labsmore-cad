"""Visible mechanical hardware. Mounting details are estimates, not a drill plan."""
from functools import lru_cache
from math import cos, sin, pi, sqrt

import FreeCAD as App
import Part

from interfaces import X, Y, Z, V, box, cylinder, rounded, profile, join
from machine import (group, part, HALF, SEAT, STOP_Y, STOP_Z, X_DEPTH, X_LEVELS,
                     AL, STEEL, DARK, RUBBER, CHROME, MOTOR_LENGTH, FOOT_Y, Y_GUIDE_X)

RED = "d52825"
BOARD = "193f3b"
MANUAL = "3018-PROVer V2 user manual steps 3, 5, 6; sizes and offsets estimated"
FASTENERS = "Simplified socket hardware; hidden thread engagement omitted"


@lru_cache(None)
def screw(radius, height, socket, grip, core):
    """Local Z points out of the mounting face. Socket is across flats."""
    s = cylinder(0, 0, 0, radius, height)
    s = s.makeFillet(min(height*.7, 2) if radius == 4.6 else min(height*.32, .7), [e for e in s.Edges if e.BoundBox.ZMin > height-.01])
    r = socket / sqrt(3)
    key = [(r*cos(i*pi/3), r*sin(i*pi/3), height*.47) for i in range(6)]
    s = s.cut(profile(key, Z*height))
    if grip:
        s = s.fuse(cylinder(0, 0, -grip, core, grip))
    return s


def bolt(pos, axis, r=4.6, h=3, key=3, grip=0, core=2.45):
    shape = screw(r, h, key, grip, core).copy()
    shape.Placement = App.Placement(V(*pos), App.Rotation(Z, axis))
    return shape


@lru_cache(None)
def dial():
    """Diamond knurl. Low diagonals connect valleys between alternating high points."""
    n = 88
    rings = []
    for row, h in enumerate((4, 4.35, 6.4, 8.5, 10.6, 12.65, 13)):
        ring = []
        for i in range(n):
            a = i*2*pi/n
            r = 9.45 if row in (0, 6) else (9.63 if (i+row)%2 else 10)
            ring.append(V(r*cos(a), r*sin(a), h))
        rings.append(ring)

    def face(points):
        return Part.Face(Part.makePolygon(points + points[:1]))

    faces = [face(rings[0][::-1]), face(rings[-1])]
    for row, (low, high) in enumerate(zip(rings, rings[1:])):
        for i in range(n):
            j = (i+1)%n
            a, b, c, d = low[i], low[j], high[j], high[i]
            if (i+row)%2:
                faces.extend([face([a,b,c]), face([a,c,d])])
            else:
                faces.extend([face([a,b,d]), face([b,c,d])])
    return Part.makeSolid(Part.makeShell(faces))


def knob(parent, name, pos, axis, shaft=True):
    g = group(parent, name, name + " • aluminium jog dial", pos)
    g.Placement = App.Placement(V(*pos), App.Rotation(Z, axis))
    if shaft:
        hub = join([cylinder(0, 0, 0, 3, 1), cylinder(0, 0, 1, 5.8, 3)])
    else:
        hub = cylinder(0, 0, 0, 5.8, 4).cut(cylinder(0, 0, -1, 4, 6))
    part(g, "Hub", "Stepped dial hub", hub, CHROME)
    part(g, "Dial", "Diamond knurl • Ø20", dial().copy(), AL)


def cross_head():
    head = cylinder(0, 0, 0, 2.55, 2.25)
    head = head.makeFillet(.65, [e for e in head.Edges if e.BoundBox.ZMin > 2.2])
    recess = join([box(-1.65, -.43, 1.1, 3.3, .86, 2), box(-.43, -1.65, 1.1, .86, 3.3, 2)])
    recess.rotate(V(), Z, 30)
    return head.cut(recess)


def chassis(doc, home):
    g = group(doc.Frame, "ChassisBolts", "Frame • socket fasteners")
    ends, sides, beams, retainers = [], [], [], []
    ya = SEAT + X_DEPTH
    for sign in (-1, 1):
        outside = sign*(HALF+6)
        for z in (10, 30):
            ends.extend(bolt((x, sign*196, z), sign*Y, grip=6)
                        for x in (10-HALF, HALF-10))
            sides.extend(bolt((outside, y, z), sign*X, grip=6) for y in FOOT_Y)
        for h, offset in zip(X_LEVELS, (-10, 10)):
            beams.append(bolt((outside, SEAT+84, home+h+offset), sign*X, grip=6))
            retainers.append(bolt((outside, ya, home+h), sign*X, grip=6))
    retainers.extend(bolt((x, 196, 26), Y, grip=6) for x in Y_GUIDE_X)
    part(g, "EndScrews", "Front and rear rail screws ×8", ends, CHROME, FASTENERS)
    part(g, "CheekScrews", "Gantry feet • M5 ×22 positions ×8", sides, CHROME, FASTENERS)
    part(g, "BeamBolts", "Crossmember anchors ×4", beams, CHROME, FASTENERS)
    part(g, "GuideBolts", "X and rear Y guide retainers ×6", retainers, CHROME, FASTENERS)
    head = cross_head()
    for axis, length in MOTOR_LENGTH.items():
        motor = doc.getObject("Drive" + axis)
        part(motor, "MotorBolts", "Recessed cross-head screws",
             [head.translated(V(x, y, length-2.6)) for x in (-15.5, 15.5)
              for y in (-15.5, 15.5)], CHROME, FASTENERS)
        if axis != "Y":
            knob(motor, "Handwheel" + axis, (0, 0, length), Z)
    knob(doc.Frame, "HandwheelY", (0, -196, 20), -Y, shaft=False)
    part(doc.SlideZ, "EarBolts", "Recessed tool retainers ×4",
         [bolt((side*35, -5, z), side*X, 2.8, 2.8, 2.5, 22, 1.5)
          for side in (-1, 1) for z in (5.5, 30.5)], CHROME, FASTENERS)
    circle = [(7.5*cos(i*pi/2), 7.5*sin(i*pi/2)) for i in range(4)]
    part(doc.SaddleX, "XNutBolts", "X • flange screws",
         [bolt((-32, X_DEPTH+dy, 18+dz), -X, 2, 1.9, 1.8) for dy,dz in circle], CHROME)
    part(doc.SlideZ, "ZNutBolts", "Z • flange screws",
         [bolt((dx, 19+dy, 34.5), Z, 2, 1.45, 1.8) for dx,dy in circle], CHROME)
    part(doc.SaddleX, "CouplingLock", "Coupler set screw",
         bolt((-3, 19, 91), -X, 1.55, 3, 1.5), DARK)
    # Represent the shanks at the core, inside the photographed body's M4 taps.
    part(doc.Microscope, "ScopeScrews", "r5 • six mounting screws",
         [bolt((x, SEAT-20, z), Y, 4.8, 4, 3, 11, 1.55) for x in (-13.5, 13.5)
          for z in (49.25, 76.25, 103.25)], STEEL, FASTENERS)
    part(doc.BK60A, "BridgeScrews", "Bridge • low head fasteners ×4",
         [bolt((x, y, 2), Z, 5, 3.8, 4, 2, 2.9) for x in (-32.5, 32.5)
          for y in (-40, 40)], DARK, FASTENERS)
    part(doc.Tilt, "HolderScrews", "Holder • three M4 positions",
         [bolt((x, y, 15.2), Z, 3.5, 2.1, 2.5, 3, 1.95)
          for x, y in ((-25, 25), (25, 25), (25, -25))], DARK, FASTENERS)


def emergency_stop(parent):
    """Panel datum at outer face of the motor-side cheek; local +Z is out."""
    g = group(parent, "EmergencyStop", "Emergency stop • right gantry plate",
              (HALF+6, STOP_Y, STOP_Z))
    g.Placement = App.Placement(g.Placement.Base, App.Rotation(Z, X))
    part(g, "StopContact", "Contact block", rounded(-10, -12, -32, 20, 24, 19, 2), DARK, MANUAL)
    part(g, "StopGasket", "Square gasket", rounded(-14, -14, -8, 28, 28, 2, 2).cut(
        cylinder(0, 0, -9, 11, 4)), RUBBER, MANUAL)
    nut = profile([(15*cos(i*pi/3), 15*sin(i*pi/3), -13) for i in range(6)], 5*Z)
    part(g, "StopNut", "Retaining nut", nut.cut(cylinder(0, 0, -14, 11, 7)), DARK, MANUAL)
    part(g, "StopBarrel", "Panel barrel and bezel", join([
        cylinder(0, 0, -13, 11, 13), cylinder(0, 0, 0, 11.5, 4)]), RUBBER, MANUAL)
    cap = cylinder(0, 0, 9, 12, 8)
    cap = cap.makeFillet(1.5, [e for e in cap.Edges if isinstance(e.Curve, Part.Circle)])
    cap = cap.cut(cylinder(0, 0, 16.7, 7.8, 1))
    part(g, "StopButton", "Mushroom • released", join([cylinder(0, 0, 4, 9, 5), cap]),
         RED, MANUAL)


def limit(parent, name, pos, normal, spacer=0):
    """X/Y module: local X vertical, Z from mounting plate toward the carriage."""
    g = group(parent, name, name + " • limit switch", pos)
    g.Placement = App.Placement(V(*pos), App.Rotation(Z, normal.cross(Z), normal, "ZXY"))
    if spacer:
        part(g, "Insulators", "7 mm PCB standoffs", [
            cylinder(x, 0, 0, 2.7, spacer).cut(cylinder(x, 0, -1, 1.6, spacer+2))
            for x in (-8.5, 8.5)], "e1e4dd", MANUAL)
    board = rounded(-11.5, -5, spacer, 23, 10, 1.4, 2)
    part(g, "LimitPCB", "Switch PCB", board.cut(tuple(
        cylinder(x, 0, spacer-1, 1.6, 4) for x in (-8.5, 8.5))), BOARD, MANUAL)
    f = spacer + 1.4
    part(g, "SwitchScrews", "M3 switch mounting pair",
         [bolt((x, 0, f), Z, 2.5, 1.6, 2, f, 1.45) for x in (-8.5, 8.5)], STEEL, FASTENERS)
    part(g, "SwitchBody", "Microswitch housing", box(-5.5, 0, f, 11, 4.8, 3.8), DARK, MANUAL)
    part(g, "Plunger", "Limit actuator", box(-2, .8, f+3.8, 4, 3, 1.6), RED, MANUAL)
    part(g, "Header", "Cable connector", box(-4, -5, f, 8, 4, 3.8), "ece8d6", MANUAL)


def vertical_limit(parent, side):
    """Z boards ride on the X carriage, not the moving tool receiver."""
    g = group(parent, "LimitZTop" if side == 1 else "LimitZBottom",
              "Z+ • upper limit" if side == 1 else "Z− • lower limit")
    g.Placement = App.Placement(V(0, 1, 18+side*55), App.Rotation(Y, 0 if side == 1 else 180))
    basis = "Upgraded Z-axis guide pp.1,8; switch envelope estimated"
    board = box(-9, -1.6, -10, 18, 1.6, 20 if side == 1 else 15)
    part(g, "ZBoard", "Z limit PCB", board.cut(tuple(
        cylinder(x, -2, 0, 1.6, 3, Y) for x in (-6, 6))), BOARD, basis)
    part(g, "SwitchScrews", "PCB mounting pair",
         [bolt((x, -1.6, 0), -Y, 2.5, 1.6, 2, 1.6, 1.45) for x in (-6, 6)], STEEL, FASTENERS)
    part(g, "SwitchBody", "Z microswitch housing", box(-5.5, 0, -10, 11, 6, 5), DARK, basis)
    part(g, "Plunger", "Z limit actuator", box(-2, 1, -11.5, 4, 3, 1.5), RED, basis)
    header = box(-4.5, 0, 5, 9, 5, 5) if side == 1 else box(-4.5, -6.6, -9, 9, 5, 5)
    part(g, "Header", "Three-pin connector", header, "ece8d6", basis)


def install(doc, home):
    chassis(doc, home)
    emergency_stop(doc.Frame)
    controller(doc.Frame, home)
    switches = group(doc.Frame, "Limits", "X / Y • frame limit switches")
    for sign in (-1, 1):
        limit(switches, "LimitXRight" if sign > 0 else "LimitXLeft",
              (sign*HALF, SEAT+X_DEPTH-13, home+18), -sign*X, 7 if sign > 0 else 0)
        limit(switches, "LimitYRear" if sign > 0 else "LimitYFront",
              (-47, sign*190, 25), -sign*Y)
        vertical_limit(doc.SaddleX, sign)


def controller(parent, home):
    """Rear view: local X to viewer's right, local Y up, +Z out of the lid."""
    g = group(parent, "Controller", "Rear controller • gantry mounted")
    g.Placement = App.Placement(V(103, SEAT+94, home+18), App.Rotation(-X, Z, Y, "ZXY"))
    basis = "Rear photo • approximate case, board and unconnected receptacles"
    part(g, "BackPlate", "Controller backplate", rounded(-75, -44, 0, 150, 88, 3, 4), AL, basis)
    part(g, "Board", "Controller board", rounded(-65, -40, 3, 130, 80, 1.6, 3), BOARD, basis)
    # A hollow cover with through openings for the sink, sockets and rocker.
    lid = rounded(-68, -43, 3, 136, 86, 19, 5)
    lid = lid.makeFillet(1.3, [e for e in lid.Edges if e.BoundBox.ZMin > 21.9])
    corners = [(x, y) for x in (-61, 61) for y in (-36, 36)]
    ports = [(-40, 33, 14, 8, 4), (-11, 33, 14, 8, 4), (18, 33, 14, 8, 4),
             (42, 33, 10, 8, 2), (61, 22, 8, 11, 3), (61, 8, 8, 11, 3)]
    ports.extend((x, -35, 7, 10, 3) for x in (-16, -7, 2, 11, 20))
    openings = [rounded(-66, -41, 2, 132, 82, 18, 4),
                rounded(-49, 9, 19, 74, 16, 4, 1.5),
                box(31, -41, 19, 21, 14, 4), box(-53, -41, 19, 30, 12, 4),
                box(-69, 3, 4, 5, 24, 12), box(-69, -30, 4, 5, 29, 12)]
    openings.extend(box(x-w/2-.5, y-h/2-.5, 19, w+1, h+1, 4) for x,y,w,h,_ in ports)
    openings.extend(cylinder(x, y, 19, 2, 4) for x,y in corners)
    cover = part(g, "ClearCover", "Rounded controller shell", lid.cut(tuple(openings)), "cce0ec", basis)
    if App.GuiUp:
        cover.ViewObject.Transparency = 68
    part(g, "CasePosts", "Controller spacers",
         [cylinder(x, y, 4.6, 3.2, 15.4) for x,y in corners], AL, basis)
    part(g, "CaseBolts", "Controller lid screws",
         [bolt((x,y,22), Z, 3.25, 2, 2.5, 2, 1.6) for x,y in corners], CHROME, basis)
    fins = [box(-48, 10, 4.6, 72, 14, 11.4)]
    fins.extend(box(-48, 10+i*1.9, 16, 72, .65, 7) for i in range(8))
    part(g, "HeatSink", "Eight horizontal cooling fins", join(fins), "0057ad", basis)
    sockets, pins = [], []
    for x,y,w,h,n in ports:
        shell = box(x-w/2, y-h/2, 4.6, w, h, 18.4)
        sockets.append(shell.cut(box(x-w/2+1, y-h/2+1, 16, w-2, h-2, 8)))
        for i in range(n):
            t = (i-(n-1)/2)*2.5
            pins.append(box(x-.35+(t if w>h else 0), y-.35+(t if w<h else 0), 16, .7, .7, 5))
    part(g, "Sockets", "Open board sockets", sockets, "f0ecdf", basis)
    part(g, "Pins", "Header pins", pins, CHROME, basis)
    part(g, "Expansion", "Expansion header", box(-52, -40, 4.6, 28, 10, 18).cut(
         box(-51, -39, 16, 26, 8, 7)), DARK, basis)
    part(g, "SwitchBezel", "Power switch bezel", rounded(31.5, -40.5, 4.6, 20, 13, 18, 1), RUBBER, basis)
    part(g, "Rocker", "Power rocker", profile([(33,-39,22.6), (50,-39,22.6),
         (50,-39,24), (33,-39,26)], 10*Y), RED, basis)
    part(g, "USBPort", "USB receptacle", box(-69,-15,4.6,14,13,10).cut(
         box(-70,-14,5.6,10,11,8)), STEEL, basis)
    part(g, "DCJack", "Power inlet", box(-69,-29,4.6,14,10,10).cut(
         cylinder(-70,-24,9.6,3.3,11,X)), DARK, basis)
    part(g, "PortShell", "D-sub shell", box(-69,4,4.6,14,22,10), AL, basis)
    insert = box(-70,5,5.3,1,20,8.6)
    part(g, "PortInsert", "D-sub socket insert", insert.cut(tuple(
         cylinder(-71, 9+i*3, 7.1+j*2.5, .66, 3, X) for i in range(5) for j in range(3))),
         "183455", basis)
