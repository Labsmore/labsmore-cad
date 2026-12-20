"""LIP-VM2 adapter and optical stack. Z=0 for each objective is its seating shoulder."""
import Part
from interfaces import X, Y, Z, V, box, cylinder, rounded, profile, join, cross_drills
from machine import group, part, SEAT, AL, STEEL, DARK, RUBBER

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
    """External clearance envelope; no optical prescription or helical threads."""
    tip = wd - PARFOCAL
    nose = front/2
    body = join([cylinder(0, 0, tip, nose, 2),
                 Part.makeCone(nose, 17, 6, V(0, 0, tip+2)),
                 cylinder(0, 0, tip+8, 17, -tip-8)])
    body = body.cut(cylinder(0, 0, tip-1, 9, 3))
    body = body.cut(ring(-10, 2, 18, 16))
    return [body, ring(-10, 2, 17, 16), ring(0, 5, 13, 10.5),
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


def microscope(parent):
    g = group(parent, "Microscope", "FB0010  /  coaxial microscope",
              (0, -SEAT, SHOULDER), "Controls.Tool == 0")
    # Keep the shoulder-to-chassis relationship editable. Moving down
    # one hole pitch lowers the whole optical train.
    g.setExpression("Placement.Base.z", f"{SHOULDER} mm - Controls.MountRow * 27 mm")
    basis = "FB0010 estimate • local VMU dimensions used as proxies; verify"
    body = rounded(-23.25, -23.25, 43, 46.5, 46.5, 66.5, 4)
    holes = [cylinder(x, 14, z, 2, 11, Y) for x in (-13.5, 13.5)
             for z in (49.25, 76.25, 103.25)]
    part(g, "FB0010", "FB0010 • tube lens chassis", body.cut(tuple(holes)), DARK, basis)
    splitter = cylinder(0, 0, 0, 21.5, 43).cut(cylinder(0, 0, -1, 13, 7))
    port = cylinder(15, 0, 23, 10, 20, X)
    part(g, "BeamSplitter", "Coaxial splitter • M26 seat", splitter.fuse(port), RUBBER, basis)
    part(g, "Tube", "1× tube • f = 200 mm", [
        cylinder(0, 0, 109.5, 17.5, 23.25),
        cylinder(0, 0, 132.75, 15.8, 25)], DARK, basis)
    part(g, "LockRings", "Camera adjustment collars",
         [ring(z, h, r, 15.8) for z, h, r in [(133, 11, 18.7), (146, 2, 17), (151, 6, 18)]],
         RUBBER, basis)
    part(g, "CMount", "C-mount • 1″–32", ring(157.75, 4, 12.7, 10), STEEL, basis)
    cam = group(g, "Camera", "HAYEAR HY-800B  /  envelope", (0, 0, 157.75))
    camera_basis = "C mount; housing estimated from photo"
    foot = rounded(-26, -26, 0, 52, 52, 8, 4).cut(cylinder(0, 0, -1, 12.7, 10))
    part(cam, "CameraBase", "HY-800B • mount", foot, "353945", camera_basis)
    housing = rounded(-26, -26, 8, 52, 52, 23, 4)
    housing = housing.cut(ring(30.5, 1, 23, 22.3)).cut(cylinder(0, 0, 7, 10, 11.526))
    part(cam, "HY800B", "HY-800B • housing", housing, DARK, camera_basis)
    part(cam, "Sensor", "Active area • 3840 × 2160", box(-3.84, -2.16, 17.526, 7.68, 4.32, 1),
         "325265", "Nominal C-mount flange distance; 2 µm pixels per lip-vm2 config")
    part(cam, "USB", "USB • connector allowance", box(-6, 26, 13, 12, 4, 6), STEEL, camera_basis)
    lamp = group(g, "Illuminator", "LED  /  unidentified", visible="Controls.ShowLED")
    elbow = profile([(35, -15, 8), (47, -15, 8), (72, -15, 33),
                     (72, -15, 38), (35, -15, 38)], Y*30)
    part(lamp, "Fold", "Right-angle light inlet", elbow, DARK)
    part(lamp, "Ferrule", "LED • ferrule", ring(38, 12, 12, 4, 55), AL)
    part(lamp, "Lamp", "LED • source envelope", join([
        cylinder(55, 0, 38, 4, 12), cylinder(55, 0, 50, 11, 59)]), RUBBER)
    part(lamp, "Cooling", "Heat sink fins", [ring(83+3*i, 1.6, 13, 11, 55)
         for i in range(9)], DARK)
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
