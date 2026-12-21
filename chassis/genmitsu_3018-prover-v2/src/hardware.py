"""Visible mechanical hardware. Mounting details are estimates, not a drill plan."""
from functools import lru_cache
from math import cos, sin, pi, sqrt

import FreeCAD as App
import Part

from interfaces import X, Y, Z, V, box, cylinder, rounded, profile, join
from machine import (group, part, HALF, SEAT, STOP_Y, STOP_Z, X_DEPTH, X_LEVELS,
                     AL, STEEL, DARK, RUBBER)

RED = "d52825"
YELLOW = "f6bd20"
BOARD = "193f3b"
MANUAL = "3018-PROVer V2 user manual steps 3, 5, 6; sizes and offsets estimated"
FASTENERS = "Simplified socket hardware; hidden thread engagement omitted"


@lru_cache(None)
def screw(radius, height, socket, grip, core):
    """Local Z points out of the mounting face. Socket is across flats."""
    s = cylinder(0, 0, 0, radius, height)
    s = s.makeFillet(min(height*.32, .7), [e for e in s.Edges if e.BoundBox.ZMin > height-.01])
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


def knob(parent, name, pos, axis, shaft=True):
    g = group(parent, name, name + " • aluminium jog dial", pos)
    g.Placement = App.Placement(V(*pos), App.Rotation(Z, axis))
    if shaft:
        part(g, "Hub", "Shaft extension", cylinder(0, 0, 0, 4, 4), STEEL)
    # Straight flutes, approximating the real knurl without a heavy thread mesh.
    points = []
    for i in range(96):
        a = 2*pi*i/96
        r = 10 if i % 2 else 9.55
        points.append((r*cos(a), r*sin(a), 4.5))
    rim = profile(points, 8*Z)
    wheel = join([rim, cylinder(0, 0, 4, 9.5, .5), cylinder(0, 0, 12.5, 9.5, .5)])
    part(g, "Dial", "Fluted Ø20 knob", wheel.cut(cylinder(0, 0, 12, 6.6, 2)), AL)
    part(g, "DialFace", "Recessed dial face", cylinder(0, 0, 12, 6.6, .7), STEEL)
    part(g, "IndexMark", "Index mark", box(-.35, 4, 12.7, .7, 2.5, .1), DARK)


def chassis(doc, home):
    g = group(doc.Frame, "ChassisBolts", "Frame • socket fasteners")
    ends, sides, beams, retainers = [], [], [], []
    ya = SEAT + X_DEPTH
    for sign in (-1, 1):
        outside = sign*(HALF+6)
        for z in (10, 30):
            ends.extend(bolt((x, sign*196, z), sign*Y, grip=6)
                        for x in (10-HALF, HALF-10))
            sides.extend(bolt((outside, y, z), sign*X, grip=6) for y in (48, 140))
        for h in X_LEVELS:
            beams.extend(bolt((outside, SEAT+84, home+h+offset), sign*X, grip=6)
                         for offset in (-10, 10))
            retainers.append(bolt((outside, ya, home+h), sign*X, grip=6))
        retainers.extend(bolt((x, sign*196, 26), sign*Y, grip=6) for x in (-60, 60))
    part(g, "EndScrews", "Front and rear rail screws ×8", ends, DARK, FASTENERS)
    part(g, "CheekScrews", "Gantry feet • M5 ×22 positions ×8", sides, DARK, FASTENERS)
    part(g, "BeamBolts", "Crossmember anchors ×8", beams, DARK, FASTENERS)
    part(g, "GuideBolts", "X and Y guide retainers ×8", retainers, STEEL, FASTENERS)
    for axis, length in (("X", 40), ("Y", 40), ("Z", 50)):
        motor = doc.getObject("Drive" + axis)
        part(motor, "MotorBolts", "End bell socket screws",
             [bolt((x, y, length), Z, 2.5, 1.8, 2) for x in (-15.5, 15.5)
              for y in (-15.5, 15.5)], RUBBER, FASTENERS)
        knob(motor, "Handwheel" + axis, (0, 0, length), Z)
    # Retain the front adjustment on the opposite end of the Y leadscrew.
    knob(doc.Frame, "FrontY", (0, -196, 20), -Y, shaft=False)
    part(doc.SlideZ, "EarBolts", "Recessed tool retainers ×4",
         [bolt((side*35, -5, z), side*X, 2.8, 2.8, 2.5, 22, 1.5)
          for side in (-1, 1) for z in (5.5, 30.5)], DARK, FASTENERS)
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
        cylinder(0, 0, -13, 11, 13), cylinder(0, 0, 0, 15, 4)]), RUBBER, MANUAL)
    part(g, "StopCollar", "Safety yellow collar", cylinder(0, 0, 4, 18, 2.5), YELLOW, MANUAL)
    cap = cylinder(0, 0, 12, 17, 10)
    cap = cap.makeFillet(2, [e for e in cap.Edges if isinstance(e.Curve, Part.Circle)])
    part(g, "StopButton", "Mushroom • released", join([cylinder(0, 0, 6.5, 10, 5.5), cap]),
         RED, MANUAL)
    arrows = []
    for angle in (0, 180):
        arc = Part.makeCylinder(12, .1, V(0, 0, 22), Z, 90).cut(cylinder(0, 0, 21, 10.5, 2))
        arrow = profile([(-2, 8.5, 22), (2, 11.25, 22), (-2, 14, 22)], .1*Z)
        mark = arc.fuse(arrow).removeSplitter()
        mark.rotate(V(), Z, angle)
        arrows.append(mark)
    part(g, "ReleaseMarks", "Twist-to-release marks", arrows, "fff6df", MANUAL)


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
    switches = group(doc.Frame, "Limits", "X / Y • frame limit switches")
    for sign in (-1, 1):
        limit(switches, "LimitXRight" if sign > 0 else "LimitXLeft",
              (sign*HALF, SEAT+X_DEPTH-13, home+18), -sign*X, 7 if sign > 0 else 0)
        limit(switches, "LimitYRear" if sign > 0 else "LimitYFront",
              (-47, sign*190, 25), -sign*Y)
        vertical_limit(doc.SaddleX, sign)
