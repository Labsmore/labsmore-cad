"""Shared geometry helpers, spindle clamp and table in original datums (mm).

These are solid geometry functions, independent of the scene and its poses.
The reference parts use +Y towards the operator for the two interchangeable
tools. Rotate those 180 degrees about Z when installing them.
"""
import FreeCAD as App
import Part

V = App.Vector
X, Y, Z = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)


def box(x, y, z, dx, dy, dz):
    return Part.makeBox(dx, dy, dz, V(x, y, z))


def cylinder(x, y, z, radius, length, axis=Z):
    return Part.makeCylinder(radius, length, V(x, y, z), axis)


def profile(points, vector):
    verts = [V(*p) for p in points]
    return Part.Face(Part.makePolygon(verts + verts[:1])).extrude(vector)


def rounded(x, y, z, dx, dy, dz, radius):
    b = box(x, y, z, dx, dy, dz)
    return b.makeFillet(radius, [e for e in b.Edges if e.BoundBox.ZLength > 0])


def join(shapes):
    return shapes[0].fuse(tuple(shapes[1:])).removeSplitter()


def cross_drills(r):
    return [cylinder(-1, 5, z, r, 77, X) for z in (5.5, 30.5)]


def clamp():
    # prover-v2_spindle-holder_52mm_r2. r1 is a differently scaled drawing.
    outline = [(0, 45), (0, 10), (9.5, 10), (9.5, 0), (22.5, 0),
               (22.5, 14), (52.5, 14), (52.5, 0), (65.5, 0), (65.5, 10),
               (75, 10), (75, 45), (50, 74), (25, 74)]
    s = profile([(x, y, 0) for x, y in outline], 36 * Z)
    return s.cut(tuple(cross_drills(2) + [cylinder(37.5, 44, -1, 26, 38)]))


def table(width=350, depth=250, thickness=10, photo=False):
    # prover2_plate_r1, or the smaller photo envelope sharing the same grid.
    shape = (rounded(0, 0, 0, width, depth, thickness, 4) if photo else
             box(0, 0, 0, width, depth, thickness))
    holes = [cylinder(width/2 + x, depth/2 + y, -1, 2.5, thickness + 2)
             for x in (-137.5, -92.5, -32.5, 32.5, 92.5, 137.5)
             for y in (-80, -40, 0, 40, 80)]
    shape = shape.cut(tuple(holes))
    if photo:
        rim = [e for e in shape.Edges if e.BoundBox.ZMin > thickness-.01]
        shape = shape.makeChamfer(.35, rim)
    return shape
