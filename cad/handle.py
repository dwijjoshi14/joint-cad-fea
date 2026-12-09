"""Handle, 6061-T6: 20 mm hub, 60 mm arm, 30 mm knob.

The hub clamps on the 6 mm shaft. The knob is 30 mm in diameter, the size the
hand grips, and it is the mass that the control model calls hand_inertia.
"""

import Part
from FreeCAD import Vector

MATERIAL = "6061-T6"

HUB_DIA = 20.0
HUB_LENGTH = 20.0
BORE_DIA = 6.0

ARM_LENGTH = 60.0
ARM_WIDTH = 20.0
ARM_THICKNESS = 10.0

KNOB_DIA = 30.0
KNOB_LENGTH = 80.0


def build():
    hub = Part.makeCylinder(HUB_DIA / 2, HUB_LENGTH, Vector(0, 0, 0), Vector(0, 0, 1))

    arm = Part.makeBox(
        ARM_LENGTH,
        ARM_WIDTH,
        ARM_THICKNESS,
        Vector(0, -ARM_WIDTH / 2, (HUB_LENGTH - ARM_THICKNESS) / 2),
    )

    knob = Part.makeCylinder(
        KNOB_DIA / 2,
        KNOB_LENGTH,
        Vector(ARM_LENGTH, 0, (HUB_LENGTH - KNOB_LENGTH) / 2),
        Vector(0, 0, 1),
    )

    handle = hub.fuse(arm).fuse(knob)
    handle = handle.cut(Part.makeCylinder(BORE_DIA / 2, HUB_LENGTH, Vector(0, 0, 0), Vector(0, 0, 1)))

    return handle.removeSplitter()
