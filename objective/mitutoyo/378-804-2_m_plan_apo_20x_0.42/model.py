"""Mitutoyo M Plan Apo 20, 378-804-2. Millimetres, shoulder at Z=0."""
import Part

from m_plan_apo import V, Z, classic_print, glass, grip, mount, turn


def stop():
    disk = turn((4.5, 3.25), (10.95, 3.25), (10.95, 4.55), (10.8, 4.7),
                (4.66, 4.7), (4.5, 4.54))
    for side in (-1, 1):
        disk = disk.cut(Part.makeCylinder(0.96, 2, V(2.7*side, -8.54*side, 3)))
    return disk


def bezel():
    rim = turn((9.68, -72.52), (9.68, -74.32), (10.05, -74.76),
               (11.04, -74.76), (11.04, -72.52))
    tool = Part.makeBox(0.85, 23, 0.95, V(-0.425, -11.5, -75))
    tool.rotate(V(), Z, -16)
    return rim.cut(tool)


def parts():
    yield "Barrel", "satin", turn(
        (11, 0), (15.58, 0), (16, -0.42), (16, -21.94), (15.89, -22.05),
        (15.89, -22.24), (16, -22.35), (16, -22.52), (15.92, -22.6),
        (14, -22.6), (14, -38), (15.88, -38), (16, -38.12),
        (16, -41.92), (15.92, -42), (15.7, -42), (15.7, -43.08),
        (15.92, -43.08), (16, -43.16), (16, -69.9), (15.05, -70.85),
        (12.8, -70.85), (12.65, -70.7), (12.65, -67), (11, -67))
    yield "Grip", "satin", grip()
    yield "Index", "green", turn((15.7, -42), (15.88, -42), (15.94, -42.06),
                                  (15.94, -43.02), (15.88, -43.08), (15.7, -43.08))
    yield "Mount", "brass", mount()
    yield "Aperture", "black", stop()
    yield "RearGlass", "glass", glass(4.49, 3.69, 0.67, 2.8)
    yield "Nose", "black", turn((10.3, -67), (12.62, -67), (12.62, -71.88),
        (12.55, -72.05), (12.55, -72.36), (11.92, -74.84), (11.76, -75),
        (11.37, -75), (11.04, -74.67), (11.04, -72.52), (10.3, -72.52))
    yield "Retainer", "black", bezel()
    yield "FrontGlass", "glass", glass(9.67, -72.54, -2.24, -70.6)
    yield "InnerSleeve", "matte", turn(
        (8.9, -70.55), (10.3, -70.55), (10.3, 2.76), (4.2, 2.76),
        (4.2, -0.9), (5.3, -2), (5.3, -60), (6, -60), (6, -62),
        (7, -62), (7, -64), (8, -64), (8, -68), (8.9, -68))
    yield "InnerGlass", "coating", glass(7.98, -64.3, -2.9, -64.03)
    yield "RearCoating", "coating", glass(4.18, -0.3, 0.85, -0.85)
    yield from classic_print(20, "0.42", "378-804-2", "D25947")
