"""Photo-based fiber LED illuminator. The output points along -Z."""
from math import cos, pi, sin, sqrt

import Part

from fiber_led.layout import (BACK_Z, BODY_D, COLLAR_D, COLLAR_LENGTH, FIN_COUNT,
                              FIN_GAP, FIN_PITCH, FIN_Z, SEAM_Z, STEM_D, STEM_LENGTH)
from objective_cad import V, X, Z, run as export, turn

R = BODY_D/2
SCREW_ANGLES = (0, 120, 240)
SCREW_Z = SEAM_Z + 3
SCREW_BASE = R - 2.6
SEAM_BREAK = 0.12


def radial(shape, angle, z):
    """Map local +Z onto an outward radial direction, starting at -Y."""
    result = shape.copy()
    result.rotate(V(), X, 90)
    result.rotate(V(), Z, angle)
    result.translate(Z*z)
    return result


def housing_blank():
    # The concealed pocket behind the cable hole is an estimate.
    pocket = R - 5
    end = FIN_Z - 1.3
    b = 0.08
    profile = [(0, end), (pocket, end), (pocket, SEAM_Z),
               (R-SEAM_BREAK, SEAM_Z), (R, SEAM_Z+SEAM_BREAK),
               (R, FIN_Z-b), (R-b, FIN_Z)]
    # Each period begins with a groove and ends in a fin. The first groove
    # is shallower; the sixth fin forms the annular rear face.
    for i in range(FIN_COUNT):
        z = FIN_Z + i*FIN_PITCH
        root = 12.5 if i == 0 else 11.5
        land, end = z + FIN_GAP, z + FIN_PITCH
        edge = 0.15 if i == FIN_COUNT-1 else b
        profile.extend([(root+b, z), (root, z+b), (root, land-b), (root+b, land),
                        (R-b, land), (R, land+b), (R, end-edge), (R-edge, end)])
    # Blind rear opening, about 55% of the outer diameter in the end views.
    bore, floor = 8.25, BACK_Z-15
    profile.extend([(bore+0.18, BACK_Z), (bore, BACK_Z-0.18),
                    (bore, floor+0.12), (bore-0.12, floor), (0, floor)])
    return turn(*profile)


def port_tool(r, start):
    """Radial drill with a shallow 45-degree mouth break."""
    return turn((0, start), (r, start), (r, R-0.20), (r+1.20, R+1), (0, R+1))


def housing():
    drill = port_tool(1.6, SCREW_BASE)
    holes = [radial(drill, a, SCREW_Z) for a in SCREW_ANGLES]
    # Empty cable entry, directly below one screw in the inverted side photo.
    holes.append(radial(port_tool(1.75, R-6), 0, SEAM_Z+8))
    solid, = housing_blank().cut(tuple(holes)).Solids
    return solid


def socket_screw():
    """Recessed silver fastener with a 1.5 mm across-flats hex socket."""
    r, base, face = 1.475, SCREW_BASE, R-0.28
    screw = turn((0, base), (r-0.12, base), (r, base+0.12), (r, face-0.18),
                 (r-0.18, face), (0, face))
    radius = 1.5/sqrt(3)
    points = [V(radius*cos(i*pi/3), radius*sin(i*pi/3), face-1.15) for i in range(6)]
    socket = Part.Face(Part.makePolygon(points+points[:1])).extrude(Z*1.65)
    lead = Part.makeCone(0.70, 1.20, 0.50, Z*(face-0.20))
    solid, = screw.cut(socket).cut(lead).Solids
    return solid


def parts():
    tip, stem, collar = -STEM_LENGTH, STEM_D/2, COLLAR_D/2
    cap = COLLAR_LENGTH
    # Pale insert is about 64% of the stem diameter; inset by 1.1 mm.
    dr, front = 3.5, tip+1.1
    yield "OutputStem", "anodized", turn(
        (0, front+1), (dr, front+1), (dr, tip+0.12), (dr+0.12, tip),
        (stem-0.18, tip), (stem, tip+0.18), (stem, -0.12), (stem-0.12, 0),
        (collar-0.32, 0), (collar, 0.32), (collar, cap-0.12), (collar-0.12, cap), (0, cap))
    yield "OutputDiffuser", "diffuser", turn(
        (0, front), (dr-0.06, front), (dr, front+0.06), (dr, front+1), (0, front+1))
    yield "FrontCap", "anodized", turn(
        (0, cap), (R-0.45, cap), (R, cap+0.45), (R, SEAM_Z-SEAM_BREAK),
        (R-SEAM_BREAK, SEAM_Z), (0, SEAM_Z))
    yield "FinnedHousing", "anodized", housing()
    screw = socket_screw()
    for i, angle in enumerate(SCREW_ANGLES, 1):
        yield f"SocketScrew{i}", "chrome", radial(screw, angle, SCREW_Z)


def run():
    export(parts, "FiberLED", diameter=BODY_D, extension=BACK_Z)
