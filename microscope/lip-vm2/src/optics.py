"""LIP-VM2 adapter and optical stack. Z=0 for each objective is its seating shoulder."""
import FreeCAD as App
from layout import OUTPUT
from interfaces import X, Y, Z, box, cylinder, profile, join, cross_drills
from machine import group, part, SEAT
from fb0010 import model as scope
from fiber_led import model as fiber_led
from objective_cad import COLORS
import hy800b

CAMERA_CLOCKING = App.Rotation(Z, 180)  # USB toward +Y, the back of the machine.
PARFOCAL = 95
SHOULDER = 70 - 6.25 - 43  # assumed upper three rows; splitter beneath body

# Magnification, photographed model directory, estimated working distance (mm).
LENSES = [(5, "378-802_m_plan_apo_5x_0.14", 34),
          (10, "378-803-2_m_plan_apo_10x_0.28", 33.5),
          (20, "378-804-2_m_plan_apo_20x_0.42", 20)]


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


def illuminator(parent):
    lamp = group(parent, "Illuminator", "Fiber LED illuminator", visible="Controls.ShowLED")
    source = group(lamp, "FiberLED", "Fiber LED • removable source",
                   (scope.body.INLET_X, 0, scope.body.INLET_Z - fiber_led.COLLAR_LENGTH))
    # Clock the empty cable entry to the rear, as in the installed photograph.
    source.Placement = App.Placement(source.Placement.Base, App.Rotation(Z, 120))
    for name, finish, shape in fiber_led.parts():
        part(source, "LED"+name, name, shape, COLORS[finish],
             "Photo-based fiber illuminator • dimensions estimated; cable omitted")


def install_objective(lens, mag, model):
    """Copy the standalone solids at their native seating plane. No external links."""
    path = OUTPUT / "objective/mitutoyo" / model / (model + ".FCStd")
    source = App.openDocument(str(path), True)
    try:
        for obj in source.Objects:
            name = f"Obj{mag}" if obj.Name == "Nose" else f"Apo{mag}{obj.Name}"
            part(lens, name, f"M Plan Apo {mag}× • {obj.Label}", obj.Shape.copy(),
                 COLORS[obj.Finish], f"Mitutoyo • {model} • {obj.Name}")
    finally:
        App.closeDocument(source.Name)
        App.setActiveDocument(lens.Document.Name)


def microscope(parent):
    g = group(parent, "Microscope", "FB0010  /  coaxial microscope",
              (0, -SEAT, SHOULDER), "Controls.Tool == 0")
    # Keep the shoulder-to-chassis relationship editable. Moving down
    # one hole pitch lowers the whole optical train.
    g.setExpression("Placement.Base.z", f"{SHOULDER} mm - Controls.MountRow * 27 mm")
    head = group(g, "ScopeBody", "FB0010 • microscope and light inlet")
    for name, finish, shape in scope.parts():
        if name == "CMount":
            # Clock the round threaded spigot with the camera to preserve thread phase.
            shape.Placement = App.Placement(App.Vector(), CAMERA_CLOCKING).multiply(shape.Placement)
        part(head, name, "FB0010 • "+name, shape, COLORS[finish],
             "Photo-based exterior • estimated dimensions, no internal optics")
    cam = group(g, "Camera", "HAYEAR HY-800B", (0, 0, scope.body.CAMERA_Z))
    cam.Placement = App.Placement(cam.Placement.Base, CAMERA_CLOCKING)
    for name, finish, shape in hy800b.parts():
        part(cam, name, "HY-800B • "+name, shape, COLORS[finish],
             "Photo-based exterior • C-mount; side threads estimated")
    illuminator(g)
    for j, (mag, model, wd) in enumerate(LENSES):
        lens = group(g, f"Lens{mag}", f"Mitutoyo M Plan Apo {mag}×  /  WD {wd} mm",
                     visible=f"Controls.Objective == {j}")
        install_objective(lens, mag, model)
