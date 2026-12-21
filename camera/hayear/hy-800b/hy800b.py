"""HAYEAR HY-800B, mm. The C-mount seating plane is Z=0, back toward +Z."""
from math import cos, pi, sin, sqrt

from objective_cad import V, Z, run as export, threaded, turn
import Part

HALF = 26.0
FRONT, SEAM, BACK = 7.0, 15.5, 38.0
USB_Z = 27.0
C_PITCH = 25.4 / 32


def c_socket():
    insert = turn((13.12, 0), (14.45, 0), (14.65, 0.2), (14.65, 6.95),
                  (12.92, 6.95), (12.74, 6.77), (12.74, 0.38))
    return threaded(insert, C_PITCH, 0.79, 6.34, 12.31, 12.81)


def socket_tool(across, depth):
    r = across/sqrt(3)
    points = [V(r*cos(i*pi/3), r*sin(i*pi/3), -0.1) for i in range(6)]
    return Part.Face(Part.makePolygon(points + points[:1])).extrude(Z*(depth+0.1))


def radial(shape, side, x, z):
    """Place a +Z tool on the near or far wall, pointing inward."""
    s = shape.copy()
    s.rotate(V(), V(1, 0, 0), 90 if side > 0 else -90)
    s.translate(V(x, side, z))
    return s


def collar():
    body = turn((14.89, 0.22), (16.68, 0.22), (17, 0.54), (17, 6.86),
                (16.86, FRONT), (14.68, FRONT), (14.68, 0.43))
    grub = Part.makeCylinder(1.0, 1.73).cut(socket_tool(1, 0.94))
    grub = grub.cut(Part.makeCone(0.67, 0.49, 0.18))
    bore = Part.makeCylinder(1.07, 3)
    screws = []
    for sign in (-1, 1):
        body = body.cut(radial(bore, sign*17.2, 0, 3.1))
        screws.append(radial(grub, sign*16.58, 0, 3.1))
    return body, Part.makeCompound(screws)


def housing(z, top, radius):
    block = Part.makeBox(2*HALF, 2*HALF, top-z, V(-HALF, -HALF, z))
    block = block.makeFillet(6.6, [e for e in block.Edges if e.BoundBox.ZLength > 1])
    # Break both edges of the visible case seam, with a softer outside edge.
    outer = z if z == FRONT else top
    block = block.makeFillet(radius, [e for e in block.Edges
                                     if abs(e.CenterOfMass.z-outer) < 1e-6])
    return block.makeChamfer(0.075, [e for e in block.Edges
                                     if abs(e.CenterOfMass.z-SEAM) < 1e-6])


def tap(diameter, pitch, depth):
    """Cutting solid for a blind tapped hole with a short entry chamfer."""
    major = diameter/2
    minor = major - 0.51*pitch
    blank = Part.makeCylinder(minor, depth+1, V(0, 0, -1))
    tool = threaded(blank, pitch, 0.94*pitch, depth-0.63*pitch,
                    major, minor-0.08*pitch)
    mouth = Part.makeCone(major+0.22, minor, major+0.22-minor, V(0, 0, -0.05))
    return tool.fuse(mouth)


def faceplate():
    plate = housing(FRONT, SEAM, 0.24)
    cuts = [Part.makeCylinder(11.6, SEAM-FRONT+2, V(0, 0, FRONT-1))]
    # The two opposite edges each have a coarse central tap and two fine taps.
    tripod, small = tap(6.35, 25.4/20, 7.8), tap(3, 0.5, 6.4)
    for side in (-HALF, HALF):
        for x in (-10, 0, 10):
            cuts.append(radial(small if x else tripod, side, x, 11.2))
    screw = Part.makeCylinder(1.93, 2.16)
    screw = screw.makeFillet(0.17, [e for e in screw.Edges if e.CenterOfMass.z < 0.01])
    screw = screw.cut(socket_tool(2, 1.31)).cut(Part.makeCone(1.28, 0.98, 0.30))
    screws = []
    for x in (-20.8, 20.8):
        for y in (-20.8, 20.8):
            p = V(x, y, FRONT)
            cuts.append(Part.makeCylinder(2.44, 3.68, p-Z).fuse(
                Part.makeCone(2.62, 2.44, 0.18, p)))
            head = screw.copy()
            head.rotate(V(), Z, x+y*0.7)
            head.translate(p+0.52*Z)
            screws.append(head)
    return plate.cut(tuple(cuts)), Part.makeCompound(screws)


def parts():
    from camera_details import markings, usb_cut, usb_parts

    body, grub = collar()
    plate, heads = faceplate()
    yield "CameraBase", "chrome", c_socket()
    yield "MountCollar", "anodized", body
    yield "SetScrews", "oxide", grub
    yield "Faceplate", "anodized", plate
    yield "FaceScrews", "oxide", heads
    # Recessed dark bore only. No sensor, film, dust cap or internal electronics.
    rear = housing(SEAM, BACK, 0.62)
    rear = rear.cut(Part.makeCylinder(11.6, 7, V(0, 0, SEAM-1)))
    for r in (20.0, 23.0):
        rear = rear.cut(turn((r-0.25, BACK+0.03), (r, BACK-0.19), (r+0.25, BACK+0.03)))
    yield "HY800B", "anodized", rear.cut(usb_cut(HALF, USB_Z))
    yield from usb_parts(HALF, USB_Z)
    yield from markings(HALF, SEAM)


def run():
    export(parts, "HY800B", diameter=2*HALF, extension=BACK)
