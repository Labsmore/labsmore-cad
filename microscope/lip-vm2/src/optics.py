"""LIP-VM2 adapter and optical stack. Z=0 for each objective is its seating shoulder."""
import Part
from interfaces import X, Y, Z, V, box, cylinder, profile, join, cross_drills
from machine import group, part, SEAT, AL, STEEL
from fb0010 import model as scope
from fiber_led import model as fiber_led
from objective_cad import COLORS
import hy800b

PARFOCAL = 95
SHOULDER = 70 - 6.25 - 43  # assumed upper three rows; splitter beneath body

# magnification, order number, NA, WD, approximate front diameter, band
LENSES = [(5, "378-802-12", 0.14, 36.5, 28.2, "c94139"),
          (10, "378-803-3", 0.28, 34, 24.7, "e6b929"),
          (20, "378-804-3", 0.42, 20, 29.2, "4a996c")]


def adapter():
    # prover-v2_vmu_spindle_r5: r4 instead has fillets and no side tool taps.
    s = join([box(0, 10, 0, 15, 14, 48.5), box(60, 10, 0, 15, 14, 48.5),
              box(15, 14, 0, 45, 10, 131),
              box(9.5, 0, 0, 13, 14, 36), box(52.5, 0, 0, 13, 14, 36)])
    # A tapered opening under the centre web, not a square slot.
    cuts = [profile([(22.5, 14, -1), (52.5, 14, -1), (55, 24, -1),
                     (20, 24, -1)], 16 * Z)] + cross_drills(1.7)
    for z in (5, 18, 31):
        for x in (5, 70):
            cuts.append(cylinder(x, 9, z, 1.25, 16, Y))
    for z in (11.75, 24.25, 36.75):
        for x in (-1, 63):
            cuts.append(cylinder(x, 17, z, 1.75, 13, X))
    for z in (43, 70, 97, 124):
        for x in (24, 51):
            cuts.extend([cylinder(x, 13, z, 5.5, 7, Y),
                         cylinder(x, 19, z, 3.3, 6, Y)])
    return s.cut(tuple(cuts)).removeSplitter()


def ring(z, height, ro, ri, x=0):
    return cylinder(x, 0, z, ro, height).cut(cylinder(x, 0, z-1, ri, height+2))


def lens_shapes(wd, front):
    """Clearance envelope; represent the hidden male thread by its root diameter."""
    tip = wd - PARFOCAL
    nose = front/2
    body = join([cylinder(0, 0, tip, nose, 2),
                 Part.makeCone(nose, 17, 6, V(0, 0, tip+2)),
                 cylinder(0, 0, tip+8, 17, -tip-8)])
    body = body.cut(cylinder(0, 0, tip-1, 9, 3))
    body = body.cut(ring(-10, 2, 18, 16))
    return [body, ring(-10, 2, 17, 16), ring(0, 5, 12.62, 10.5),
            cylinder(0, 0, tip+1.4, 9, 0.6)]


def barrel_print(mag, na):
    """Conformal ink on the cylindrical land; no font required when opening."""
    letters = []
    for text, size, z in (("M Plan Apo", 2.8, -22), (f"{mag}×", 5, -31),
                          (f"NA {na}", 2.3, -37)):
        wires = Part.makeWireString(text, "/usr/share/fonts/dejavu/", "DejaVuSans.ttf", size)
        line = Part.makeCompound([Part.makeFace(w, "Part::FaceMakerBullseye").extrude(Z*9)
                                  for w in wires if w])
        line.translate(V(-line.BoundBox.Center.x, z, 11))
        line.rotate(V(), X, 90)
        letters.extend(line.Solids)
    return Part.makeCompound(letters).common(ring(-40, 24, 17.04, 17))


def illuminator(parent):
    lamp = group(parent, "Illuminator", "Fiber LED illuminator", visible="Controls.ShowLED")
    source = group(lamp, "FiberLED", "Fiber LED • removable source",
                   (scope.body.INLET_X, 0, scope.body.INLET_Z))
    for name, finish, shape in fiber_led.parts():
        part(source, "LED"+name, name, shape, COLORS[finish],
             "Photo-based fiber illuminator • dimensions estimated; cable omitted")


def microscope(parent):
    g = group(parent, "Microscope", "FB0010  /  coaxial microscope",
              (0, -SEAT, SHOULDER), "Controls.Tool == 0")
    # Keep the shoulder-to-chassis relationship editable. Moving down
    # one hole pitch lowers the whole optical train.
    g.setExpression("Placement.Base.z", f"{SHOULDER} mm - Controls.MountRow * 27 mm")
    head = group(g, "ScopeBody", "FB0010 • microscope and light inlet")
    for name, finish, shape in scope.parts():
        part(head, name, "FB0010 • "+name, shape, COLORS[finish],
             "Photo-based exterior • estimated dimensions, no internal optics")
    cam = group(g, "Camera", "HAYEAR HY-800B", (0, 0, scope.body.CAMERA_Z))
    for name, finish, shape in hy800b.parts():
        part(cam, name, "HY-800B • "+name, shape, COLORS[finish],
             "Photo-based exterior • C-mount; side threads estimated")
    illuminator(g)
    for j, (mag, code, na, wd, front, color) in enumerate(LENSES):
        lens = group(g, f"Lens{mag}", f"Mitutoyo M Plan Apo {mag}×  /  WD {wd} mm",
                     visible=f"Controls.Objective == {j}")
        geo = lens_shapes(wd, front)
        for label, shape, tint in zip(("Barrel", "Index ring", "M26 × 36 TPI", "Front glass"),
                                      geo, [AL, color, STEEL, "366977"]):
            part(lens, f"Obj{mag}", label, shape, tint,
                 f"{code} • NA {na}, WD {wd} mm, 95 mm parfocal; contour simplified")
        part(lens, f"Marking{mag}", f"M Plan Apo {mag}× • NA {na}", barrel_print(mag, na),
             "17191c", "Illustrative identification print, 0.04 mm allowance")
