"""Coupling shaft, 6 h6 x 70 mm, 6061-T6.

Two 5 mm flats, 10 mm long, sit 40 mm apart centre to centre. That is the
40 mm between clamp faces that the control model uses for its coupling
stiffness, G pi d^4 / (32 L).
"""

import Part
from FreeCAD import Vector

MATERIAL = "6061-T6"

SHAFT_DIA = 6.0
SHAFT_LENGTH = 70.0

FLAT_ACROSS_MM = 5.0
FLAT_LENGTH = 10.0
FLAT_CENTRE_1 = 15.0
FLAT_CENTRE_2 = 55.0


def build():
    shaft = Part.makeCylinder(SHAFT_DIA / 2, SHAFT_LENGTH, Vector(0, 0, 0), Vector(0, 0, 1))

    flat_y = SHAFT_DIA / 2 - (SHAFT_DIA - FLAT_ACROSS_MM)
    for centre in (FLAT_CENTRE_1, FLAT_CENTRE_2):
        cutter = Part.makeBox(
            SHAFT_DIA,
            10.0,
            FLAT_LENGTH,
            Vector(-SHAFT_DIA / 2, flat_y, centre - FLAT_LENGTH / 2),
        )
        shaft = shaft.cut(cutter)

    return shaft.removeSplitter()
