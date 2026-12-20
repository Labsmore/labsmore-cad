"""BK60A tip/tilt stage, sample holder and proposed bed adapter."""
from pathlib import Path

import Part
from interfaces import V, cylinder, rounded
from machine import group, part, BED, STEEL, DARK

VENDOR = Path(__file__).resolve().parents[1] / "vendor"
STAGE_MODELS = {variant: VENDOR / f"bk60a-{variant}_asm.stp" for variant in ("m6", "22")}
SPACER = 6
STAGE = 20.2  # -8 base to 12.2 top of the marking (12.1 large face)
SAMPLE = BED + SPACER + STAGE + 3


def holder():
    # bk-60a_holder_r1 deliberately omits the hole at (4.5, 4.5).
    shape = rounded(0, 0, 0, 59, 59, 3, 3)
    return shape.cut(tuple(cylinder(x, y, -1, 2.15, 5)
                           for x, y in [(4.5, 54.5), (54.5, 54.5), (54.5, 4.5)]))


def riser():
    """Proposed bridge between the two hole grids, not an as-built part."""
    b = rounded(-46, -51, 0, 92, 102, SPACER, 5)
    cuts = []
    for x in (-32.5, 32.5):
        for y in (-40, 40):
            cuts.extend([cylinder(x, y, -1, 3.2, 8), cylinder(x, y, 2, 5.5, 5)])
    for x, y in ((0, 25), (0, -25), (25, 0), (-25, 0)):
        cuts.append(cylinder(x, y, -1, 1.65, 8))
    # Underside of the OEABT STEP has four springs proud of the base.
    for x, y in ((4.97, 16.99), (-13.04, 20.99), (-21.04, 12.99), (-17.03, -5.03)):
        cuts.append(cylinder(x, y, 3, 3.5, 4))
    cuts.append(cylinder(0, 0, -1, 11, 8))
    return b.cut(tuple(cuts)).removeSplitter()


def stage(parent, refs):
    support = group(parent, "BK60A", "BK-60A  /  adjustable sample", (0, 0, BED),
                    "Controls.ShowStage")
    support.setExpression("Placement.Base.z", f"{BED} mm + Controls.TableSize * 4 mm")
    part(support, "Riser", "Concept • bed to BK60A", riser(), "527681",
         "Proposed 6 mm interface; verify hardware before machining")
    fixed = group(support, "StageBase", "OEABT  /  fixed", (0, 0, SPACER+8))
    tilt = group(fixed, "Tip", "Tip  /  X")
    tilt.setExpression("Placement.Rotation", "create(<<rotation>>; vector(1;0;0); Controls.TipAngle)")
    top = group(tilt, "Tilt", "Tilt  /  Y")
    top.setExpression("Placement.Rotation", "create(<<rotation>>; vector(0;1;0); Controls.TiltAngle)")
    for j, (variant, model) in enumerate(STAGE_MODELS.items()):
        source = model.name
        shapes = Part.read(str(model)).Solids
        assert len(shapes) == 17 and abs(shapes[0].BoundBox.ZMin + 8) < 0.01
        part(fixed, "Base" + variant, "Base • BK60A-" + variant.upper(), shapes[0],
             DARK, source, f"Controls.StageVariant == {j}")
        if j:
            continue  # only the base aperture differs
        part(top, "Platform", "60 × 60 • upper platform", shapes[1], "363d47", source)
        part(fixed, "Pivot", "Pivot ball", shapes[2], STEEL, source)
        part(fixed, "Adjusters", "Tip / tilt adjusters", shapes[3:5], "646c74", source)
        part(fixed, "Springs", "Preload springs and lower pins",
             [shapes[i] for i in (5, 6, 8, 9, 11, 12, 13, 15)], STEEL, source)
        part(top, "Pins", "Upper pins", [shapes[i] for i in (7, 10, 14, 16)], STEEL, source)
    part(top, "HolderR1", "Sample holder • r1", refs["HolderR1"].translated(
        V(-29.5, -29.5, 12.2)), "abaeb2", "bk-60a_holder_r1.SLDPRT")
