"""Red-band M Plan Apo 5×. The rear face shows the serial, not a part suffix."""
from layout import LENGTH
from m_plan_apo import baffles, glass, lettering, maker, rear_cell, short_body, turn


def parts():
    yield from short_body(start=23.2, band=40.15, band_width=1.55, nose_depth=1.6, color="red")
    yield from rear_cell("satin", clear=5.78, hole_x=2.93, hole_y=-6.91, hole_radius=0.74)

    # Short tapered nose, broad flat black lip and a second recessed retaining ring.
    z = -LENGTH
    yield "Nose", "black", turn(
        (10.04, z+5.1), (12.56, z+5.1), (12.56, z+1.45), (11.17, z+0.1),
        (10.97, z), (10.27, z), (10.04, z+0.27))
    yield "Retainer", "matte", turn(
        (8.50, z+0.94), (8.78, z+0.61), (9.09, z+0.61), (9.27, z+0.42),
        (9.91, z+0.42), (10.02, z+0.53), (10.02, z+3.3), (8.50, z+3.3))
    yield "FrontGlass", "glass", glass(8.48, z+1.75, -1.22, z+3.36)
    yield from baffles()

    # This specimen uses three spaced lines and places the serial below the brand.
    yield "Series", "ink", lettering("M  Plan  Apo", 22.4, 2.98, 46.45, bold=True)
    yield "Magnification", "ink", lettering("5×   /   0.14", 17.96, 2.56, 51.14, bold=True)
    yield "Infinity", "ink", lettering("∞  /  0      f = 200", 23.4, 2.28, 55.64)
    yield "Maker", "ink", maker(180, 46.18)
    yield "Origin", "ink", lettering("MADE IN JAPAN", 14.2, 1.53, 50.61, 180)
    yield "Serial", "ink", lettering("G64124703", 16.1, 2.18, 54.47, 180)
