"""Build the native FreeCAD scene and interchange solids. See NOTES.md."""
import FreeCAD as App  # Embedded startup clears some names from __main__.
import Part
import json
import os
from pathlib import Path
import sys
import traceback

from layout import REPO, OUTPUT, SCOPE, CHASSIS, HOLDER, NAME, DOC, CHECK

sys.path[:0] = [str(REPO / component / "src") for component in (CHASSIS, HOLDER)]
sys.path.extend([str(REPO / "accessory/illuminator"), str(REPO / "objective"),
                 str(REPO / "microscope")])
sys.path.append(str(REPO / "camera/hayear/hy-800b"))
import hy800b
from interfaces import V, Z, clamp, table
from hardware import install
from machine import frame, carriage, bed, FRONT_SEAT, Y_GUIDE_X
from optics import LENSES, PARFOCAL, SHOULDER, adapter, microscope
from sample_holder import SAMPLE, STAGE_MODELS, stage, holder, riser

HOME = SAMPLE + PARFOCAL - SHOULDER
SCOPE_STEP = OUTPUT / SCOPE / "step"
CHASSIS_STEP = OUTPUT / CHASSIS / "step"
HOLDER_STEP = OUTPUT / HOLDER / "step"

# Original SolidWorks source, geometry function, destination for the reconstructed part.
REFERENCES = {
    "Spindle52": ("3018-prover-v2/prover-v2_spindle-holder_52mm_r2", clamp, CHASSIS_STEP),
    "LipVM2": ("lip-vm2/v1_static/prover-v2_vmu_spindle_r5", adapter, SCOPE_STEP),
    "PlateR1": ("3018-prover-v2/prover2_plate_r1", table, CHASSIS_STEP),
    "HolderR1": ("holder/bk-60a_holder_r1", holder, HOLDER_STEP),
}


def controls(doc):
    c = doc.addObject("App::VarSet", "Controls")
    c.Label = "00   Controls  •  tool / lens / axes"

    def choice(name, values, index=0):
        c.addProperty("App::PropertyEnumeration", name, "Configuration")
        setattr(c, name, values)
        setattr(c, name, index)

    choice("Tool", ["LIP-VM2 r5", "52 mm spindle holder r2"])
    choice("Objective", [f"{mag}x" for mag, _, _ in LENSES])
    choice("MountRow", ["Upper 3 rows", "Lower 3 rows"])
    choice("TableSize", ["Photo 300 x 180", "Plate r1 350 x 250"])
    choice("StageVariant", ["BK60A-M6", "BK60A-22"])
    for name in ("ShowStage", "ShowLED"):
        c.addProperty("App::PropertyBool", name, "Configuration")
        setattr(c, name, True)
    for key, low, high in (("TravelX", 10, 275), ("TravelY", 10, 170), ("TravelZ", -48.5, -1)):
        c.addProperty("App::PropertyFloatConstraint", key, "Motion (mm)",
                      f"pyuscope soft range {low} to {high} mm; midpoint is model zero")
        setattr(c, key, ((low+high)/2, low, high, 0.25))
    for key in ("TipAngle", "TiltAngle"):
        c.addProperty("App::PropertyAngle", key, "Platform", "Visualisation only; keep near zero")
        setattr(c, key, 0)
    wd5, wd10, wd20 = (wd for _, _, wd in LENSES)
    for key, expression in (
        ("WorkingDistance", f"Objective == 0 ? {wd5} mm : (Objective == 1 ? {wd10} mm : {wd20} mm)"),
        ("FocusOffset", "(TravelZ + 24.75 - MountRow * 27 - TableSize * 4) * 1 mm"),
        ("TipToHolder", "WorkingDistance + FocusOffset")):
        c.addProperty("App::PropertyDistance", key, "Level stage at centre",
                      "Only for LIP, stage present, level and centred. Negative = overlap.")
        c.setExpression(key, expression)
        c.setEditorMode(key, 1)
    return c


def make_document(refs):
    doc = App.newDocument("ProverV2")
    doc.Label = NAME
    controls(doc)
    frame(doc, HOME)
    saddle = bed(doc, refs)
    stage(saddle, refs)
    slide = carriage(doc, HOME, refs)
    microscope(slide)
    install(doc, HOME)
    doc.recompute()
    return doc


def manifest(refs):
    report = {}
    for name, shape in refs.items():
        assert shape.isValid() and len(shape.Solids) == 1
        circles = set()
        for e in shape.Edges:
            curve = e.Curve
            if isinstance(curve, Part.Circle):
                circles.add(tuple(round(v, 5) for v in (*curve.Location, curve.Radius)))
        report[name] = dict(source=REFERENCES[name][0], faces=len(shape.Faces),
                            volume_mm3=shape.Volume, circles=sorted(circles),
                            points=sorted(tuple(round(v, 5) for v in p.Point) for p in shape.Vertexes))
    (CHECK / "geometry.json").write_text(json.dumps(report, indent=2) + "\n")


def walk(parent, transform=None):
    transform = transform or App.Placement()
    objects = parent.RootObjects if hasattr(parent, "RootObjects") else parent.Group
    for obj in objects:
        if not obj.Visibility:
            continue
        if obj.TypeId == "App::Part":
            yield from walk(obj, transform.multiply(obj.Placement))
        elif obj.TypeId == "Part::Feature":
            shape = obj.Shape.copy()
            shape.Placement = transform.multiply(obj.Placement)
            yield obj, shape


def state(doc):
    doc.recompute()
    bad = [(o.Name, o.getStatusString()) for o in doc.Objects if not o.isValid()]
    assert not bad, bad
    return {o.Name: s for o, s in walk(doc)}


def check(doc):
    c = doc.Controls
    shapes = state(doc)
    assert "LipVM2" in shapes and "Spindle52" not in shapes and "PhotoBed" in shapes
    assert "Basem6" in shapes and "Base22" not in shapes
    assert "Obj5" in shapes and "Obj10" not in shapes and "Obj20" not in shapes
    assert all(doc.getObject("Handwheel"+axis) for axis in "XYZ")
    assert all(doc.getObject("Limit"+side) for side in
               ("XLeft", "XRight", "YFront", "YRear", "ZTop", "ZBottom"))
    assert {"StopButton", "ClearCover", "HeatSink", "Coupling", "XNut", "ZNut"} <= shapes.keys()
    assert doc.HandwheelY in doc.Frame.Group and doc.HandwheelY not in doc.DriveY.Group
    assert len(shapes["MotorMount"].Solids) == 4
    assert not {"ReleaseMarks", "IndexMark", "StopCollar"} & shapes.keys()
    light = [o.Name for o in doc.FiberLED.Group]
    assert light and set(light) <= shapes.keys()
    receiver = shapes["InletBarrel"]
    for name in light:
        assert shapes[name].common(receiver).Volume < 1e-6, name
    cap = shapes["LEDFrontCap"]
    seat = receiver.optimalBoundingBox(False).ZMax
    assert abs(cap.optimalBoundingBox(False).ZMin - seat) < 1e-5
    # A point or collar touching the inlet is insufficient. Check the contact annulus.
    def seat_face(shape):
        return max((f for f in shape.Faces if isinstance(f.Surface, Part.Plane)
                    and abs(f.CenterOfMass.z - seat) < 1e-5), key=lambda f: f.Area)
    contact = seat_face(cap).common(seat_face(receiver)).Area
    assert contact > 450, contact
    features = [o for o in doc.Objects if o.TypeId == "Part::Feature"]
    for o in features:
        assert o.Shape.Solids and o.Shape.isValid() and o.Shape.Volume > 0, o.Name
    summary = [f"FreeCAD {'.'.join(App.Version()[:3])} • {len(features)} valid shape features",
               f"Default: {len(shapes)} visible features, {sum(len(s.Solids) for s in shapes.values())} solids"]
    summary.append(f"Fiber LED flush on receiver: {contact:.2f} mm² face contact, no interference")
    shafts = shapes["XGuides"].Solids
    assert all(abs(s.BoundBox.ZLength - 10) < 1e-5 for s in shafts)
    assert abs(abs(shafts[0].BoundBox.Center.z - shafts[1].BoundBox.Center.z) - 69) < 1e-5
    assert abs(shapes["PhotoBed"].BoundBox.ZLength - 6) < 1e-5
    front = shapes["EndPlate"]
    assert 0 < FRONT_SEAT < 6
    for x in Y_GUIDE_X:
        assert front.isInside(V(x, -196+(6-FRONT_SEAT)/2, 26), 1e-6, False)
        assert not front.isInside(V(x, -190-FRONT_SEAT/2, 26), 1e-6, False)
    assert all(abs(s.BoundBox.YMin+190+FRONT_SEAT) < 1e-5 for s in shapes["YGuides"].Solids)
    retainers = shapes["GuideBolts"].Solids
    assert len(retainers) == 6 and sum(s.BoundBox.YMax > 196 for s in retainers) == 2
    assert all(s.BoundBox.YMin > -190 for s in retainers)
    assert len(shapes["EndScrews"].Solids) == 8
    summary.append(f"Y guides: rear bolts only, estimated {FRONT_SEAT} mm blind front seats")
    flange = shapes["CameraFlange"].optimalBoundingBox().ZMax
    assert abs(shapes["CameraBase"].optimalBoundingBox().ZMin - flange) < 1e-5
    assert abs(shapes["HY800B"].BoundBox.ZMax - flange - hy800b.BACK) < 1e-5
    assert shapes["USB"].BoundBox.YMin > 0 and "Sensor" not in shapes
    assert shapes["CMount"].common(shapes["CameraBase"]).Volume < 1e-5
    summary.append("HY-800B: seated on tube, C-mount helices clear; USB on rear (+Y), no sensor")
    for idx, (mag, model, wd) in enumerate(LENSES):
        c.Objective = idx
        ps = state(doc)
        assert sum(doc.getObject(f"Lens{m}").Visibility for m, *_ in LENSES) == 1
        assert doc.getObject(f"Lens{mag}").Visibility
        assert all(f"Apo{mag}{key}" in ps for key in ("Grip", "Index", "Mount", "Serial", "Magnification"))
        assert ps["BeamSplitter"].common(ps[f"Apo{mag}Mount"]).Volume < 1e-5
        summary.append(f"{model}: detailed objective, M26 thread clear")
        tip = ps[f"Obj{mag}"].BoundBox.ZMin
        top = ps["HolderR1"].BoundBox.ZMax
        assert abs(top-SAMPLE) < 1e-5 and abs(tip-top-wd) < 1e-5, (tip, top, wd)
        assert abs(c.TipToHolder.Value-wd) < 1e-5
        summary.append(f"{mag}x: tip at {tip:.2f}, holder top at {top:.2f}, gap {tip-top:.2f} mm")
    c.TravelZ = -48.5
    lowest = state(doc)
    assert abs(c.TipToHolder.Value + 3.75) < 1e-5
    assert lowest["Obj20"].common(lowest["HolderR1"]).Volume > 0
    summary.append("WARNING: 20x at Z=-48.5, upper rows, centered/level: "
                   "3.75 mm overlap in assumed layout, not a measured machine limit.")
    c.TravelZ = -24.75
    c.Objective = 0
    c.Tool = 1
    c.StageVariant = 1
    c.TableSize = 1
    other = state(doc)
    assert {"Spindle52", "PlateR1", "Base22"} <= other.keys()
    assert not {"LipVM2", "FB0010", "PhotoBed", "Basem6", "HY800B"} & other.keys()
    assert other["Spindle52"].common(other["Receiver"]).Volume < 1e-6
    assert abs(other["HolderR1"].BoundBox.ZMax - SAMPLE - 4) < 1e-5
    assert abs(other["PlateR1"].BoundBox.ZMax - other["Riser"].BoundBox.ZMin) < 1e-5
    envelope = Part.makeCompound([s for _, s in walk(doc.SaddleX)]).BoundBox
    dimensions = (envelope.XLength, envelope.YLength, envelope.ZLength)
    assert all(abs(a-b) < 1e-4 for a, b in zip(dimensions, (76, 146.2, 201))), dimensions
    summary.append("V2 XZ module with clamp: 76 × 146.2 × 201; Ø10 X rods on 69 centres")
    c.Tool = c.TableSize = c.StageVariant = 0
    c.ShowLED = c.ShowStage = False
    unlit = state(doc)
    assert not {*light, "HolderR1", "Platform"} & unlit.keys()
    assert {"InletBarrel", "IlluminationBlock"} <= unlit.keys()
    c.ShowLED = c.ShowStage = True
    c.TipAngle, c.TiltAngle = 1, -1
    tilted = state(doc)
    assert tilted["HolderR1"].BoundBox.ZLength > 4
    c.TipAngle = c.TiltAngle = 0
    for x, y, z in [(10, 10, -48.5), (275, 170, -1)]:
        c.TravelX, c.TravelY, c.TravelZ = x, y, z
        moved = state(doc)
        assert abs(moved["Obj5"].BoundBox.Center.x - (x-142.5)) < 1e-5
        assert abs(moved["PhotoBed"].BoundBox.Center.y - (90-y)) < 1e-5
        assert abs(moved["Obj5"].BoundBox.ZMin - (SAMPLE+LENSES[0][2]+z+24.75)) < 1e-5
        for switch, target in ((doc.LimitXRight, "BearingX"), (doc.LimitXLeft, "BearingX"),
                               (doc.LimitYRear, "YBearings"), (doc.LimitYFront, "YBearings"),
                               (doc.LimitZTop, "Receiver"), (doc.LimitZBottom, "Receiver")):
            actuator = next(o for o in switch.Group if o.Name.startswith("Plunger"))
            gap = moved[actuator.Name].distToShape(moved[target])[0]
            assert gap > 0.01, (switch.Name, gap)
            if gap < 20:
                summary.append(f"{switch.Name} actuator gap at modeled endpoint: {gap:.2f} mm")
    c.TravelX, c.TravelY, c.TravelZ = 142.5, 90, -24.75
    c.MountRow = 1
    assert abs(state(doc)["Obj5"].BoundBox.ZMin - SAMPLE - (LENSES[0][2] - 27)) < 1e-5
    c.MountRow = 0
    assert state(doc).keys() == shapes.keys()
    summary.append("Tool, bed, stage variant, row, LED, stage, tilt and XYZ switches passed")
    # Check individual critical mating pairs, not a full swept collision test.
    for a, b in [("LipVM2", "Receiver"), ("LipVM2", "FB0010"), ("BeamSplitter", "LipVM2"),
                 ("HolderR1", "Platform"), ("Riser", "Basem6"), ("Springs", "Riser"),
                 ("PhotoBed", "Riser"), ("Receiver", "ZGuides"), ("BearingX", "XGuides"),
                 ("StopBarrel", "Uprights"), ("Receiver", "EarBolts"), ("LipVM2", "EarBolts"),
                 ("ScopeScrews", "LipVM2"), ("ScopeScrews", "FB0010"),
                 ("HolderScrews", "HolderR1"), ("ClearCover", "HeatSink"),
                 ("ClearCover", "Sockets"), ("ClearCover", "CaseBolts"),
                 ("ZCaps", "Coupling"), ("ZCaps", "ZGuides"), ("Coupling", "CouplingLock"),
                 ("ZCaps", "BearingX"), ("ZCaps", "MotorMount"), ("BearingX", "XNut"),
                 ("BearingX", "XRaces"), ("Receiver", "ZRaces"), ("Receiver", "ZNut"),
                 ("Uprights", "BeamBolts"), ("Uprights", "CheekScrews"),
                 ("EndPlate", "YGuides"), ("EndPlate001", "GuideBolts")]:
        volume = shapes[a].common(shapes[b]).Volume
        summary.append(f"{a} / {b} overlap: {volume:.6f} mm³")
        assert volume < 1e-5, summary[-1]
    print(*summary, sep="\n")
    return summary


def accessories(doc):
    """Convenience exports in component datums rather than machine coordinates."""
    items = {
        SCOPE_STEP / "EST_HY-800B.step": [s for _, s in walk(doc.Camera)],
        SCOPE_STEP / "EST_LED.step": [s for _, s in walk(doc.Illuminator)],
        SCOPE_STEP / "EST_FB0010.step": [s for _, s in walk(doc.ScopeBody)],
        SCOPE_STEP / "EST_optical_stack_5x.step": [s for _, s in walk(doc.Microscope)],
        HOLDER_STEP / "BK60A-M6_holder_bridge.step": [s for _, s in walk(doc.BK60A)],
        CHASSIS_STEP / "EST_E_stop.step": [s for _, s in walk(doc.EmergencyStop)],
        CHASSIS_STEP / "EST_limit_switch.step": [s for _, s in walk(doc.LimitXLeft)],
    }
    doc.Controls.Objective = 1
    doc.recompute()
    items[SCOPE_STEP / "EST_optical_stack_10x.step"] = [s for _, s in walk(doc.Microscope)]
    doc.Controls.Objective = 0
    doc.Controls.Tool = 1
    doc.Controls.ShowStage = False
    items[CHASSIS_STEP / "3018-PROVer-V2-52mm.step"] = list(state(doc).values())
    doc.Controls.Tool = 0
    doc.Controls.ShowStage = True
    doc.recompute()
    for path, solids in items.items():
        shape = Part.makeCompound(solids)
        shape.exportStep(str(path))
        result = Part.read(str(path))
        assert result.isValid() and len(result.Solids) == len(shape.Solids), path
        assert abs(result.Volume/shape.Volume - 1) < 1e-5, path
        print("Verified", path.name, len(result.Solids), "solids")


def export_part(shape, step_dir, name):
    """Export a locally modelled part in its original datum (mm)."""
    shape.exportStep(str(step_dir / (name + ".step")))
    stl_dir = step_dir.parent / "stl"
    stl_dir.mkdir(exist_ok=True)
    shape.exportStl(str(stl_dir / (name + ".stl")), 0.01)


def export_models(doc, refs):
    accessories(doc)
    for name, shape in refs.items():
        source, _, destination = REFERENCES[name]
        export_part(shape, destination, Path(source).name)
    export_part(riser(), HOLDER_STEP, "CONCEPT_BK60A_bridge")
    for mag, model, _ in LENSES:
        code = model.split("_")[0]
        solids = [o.Shape for o in doc.getObject(f"Lens{mag}").Group]
        Part.makeCompound(solids).exportStep(str(SCOPE_STEP / f"MPlanApo_{mag}x_{code}.step"))
    report = []
    for index, mag in ((1, 10), (0, 5)):
        doc.Controls.Objective = index
        doc.recompute()
        report.append(export_assembly(doc, mag))
    return "\n".join(report)


def export_assembly(doc, mag):
    active = list(walk(doc))
    expected = Part.makeCompound([s for _, s in active])
    target = SCOPE_STEP / f"{NAME}-{mag}x.step"
    # Freeze one configuration in global coordinates (no hidden alternatives).
    if App.GuiUp:
        import ImportGui
        flat = App.newDocument("Exchange")
        for obj, shape in active:
            o = flat.addObject("Part::Feature", obj.Name)
            o.Label = obj.Label
            o.Shape = shape
            o.ViewObject.ShapeColor = obj.ViewObject.ShapeColor
        flat.recompute()
        ImportGui.export(flat.Objects, str(target))
        App.closeDocument(flat.Name)
    else:
        expected.exportStep(str(target))
    actual = Part.read(str(target))
    assert actual.isValid() and len(actual.Solids) == len(expected.Solids)
    assert abs(actual.Volume - expected.Volume) < expected.Volume * 1e-5
    return f"{mag}× STEP readback: {len(actual.Solids)} solids; relative volume error {abs(actual.Volume/expected.Volume-1):.3g}"


def main():
    missing = [str(path) for path in STAGE_MODELS.values() if not path.is_file()]
    if missing:
        raise FileNotFoundError("Missing local vendor models (see microscope/lip-vm2/NOTES.md):\n"
                                + "\n".join(missing))
    for directory in (SCOPE_STEP, CHASSIS_STEP, HOLDER_STEP, CHECK):
        directory.mkdir(parents=True, exist_ok=True)
    refs = {k: f() for k, (_, f, _) in REFERENCES.items()}
    manifest(refs)
    doc = make_document(refs)
    if App.GuiUp:
        import FreeCADGui as Gui
        view = Gui.activeDocument().activeView()
        view.setCameraOrientation(App.Rotation(Z, 24).multiply(App.Rotation(V(1, 0, 0), 64)))
        view.fitAll()
        Gui.updateGui()
    print("Saving", DOC)
    doc.saveAs(str(DOC))
    App.closeDocument(doc.Name)
    doc = App.openDocument(str(DOC))
    report = check(doc)
    report.append(export_models(doc, refs))
    print(report[-1])
    (CHECK / "validation.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
    App.closeDocument(doc.Name)


def run(gui=True):
    try:
        if gui:
            import FreeCADGui as Gui
            from PySide import QtCore, QtWidgets
            app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
            timer = QtCore.QTimer()
            # Never import an older user's preferences into a batch process.
            def modal_check():
                w = app.activeModalWidget()
                if w and w.objectName() == "Gui__Dialog__DlgVersionMigrator":
                    w.reject()
                    return
                if w:
                    os.write(2, ("Batch build needs interaction: " + w.windowTitle() + "\n").encode())
                    os._exit(1)
            timer.timeout.connect(modal_check)
            timer.start(500)
            Gui.showMainWindow()
            print("FreeCAD GUI ready", flush=True)
        main()
    except Exception:
        traceback.print_exc()
        if gui:
            os._exit(1)
        raise
    if gui:
        sys.stdout.flush()
        os._exit(0)


if __name__ == "__main__":
    run("--gui" in sys.argv)
