"""Yellow-band M Plan Apo 10×, 378-803-2, serial D14759."""
from layout import LENGTH
from m_plan_apo import baffles, classic_print, glass, rear_cell, short_body, turn


def parts():
    yield from short_body(start=22.6, band=42.0, band_width=0.96, nose_depth=2.2, color="yellow")
    yield from rear_cell("brass", clear=5.66, hole_x=2.76, hole_y=7.28, hole_radius=0.99)

    # The 10× has a nearly cylindrical nose and a bright inner ring bordering the glass.
    z = -LENGTH
    yield "Nose", "black", turn(
        (11.36, z+5.7), (12.5, z+5.7), (12.5, z+1.15), (12.31, z+0.96),
        (12.31, z+0.41), (12.05, z+0.08), (11.97, z), (11.52, z), (11.36, z+0.17))
    yield "Retainer", "black", turn(
        (10.38, z+2.94), (10.38, z+0.94), (10.75, z+0.57),
        (11.01, z+0.57), (11.29, z+0.32), (11.34, z+0.32), (11.34, z+2.94))
    yield "InnerRim", "satin", turn(
        (9.91, z+2.56), (9.91, z+1.22), (10.17, z+1.03),
        (10.36, z+1.03), (10.36, z+2.56))
    yield "FrontGlass", "glass", glass(9.89, z+1.82, -1.62, z+3.25)
    yield from baffles()
    yield from classic_print(10, "0.28", "378-803-2", "D 14759")
