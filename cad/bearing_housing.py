"""Bearing housing, 6061-T6, 50 x 50 x 18 mm.

Two 606 bearings (6 x 17 x 6 mm) sit in a 17 H7 bore, 12 mm deep, and are
stopped by a 1 mm shoulder. The housing bolts to the mount plate on four M4
standoffs at 40 mm spacing.
"""

import Part
from FreeCAD import Vector

MATERIAL = "6061-T6"

BLOCK_X = 50.0
BLOCK_Y = 50.0
BLOCK_Z = 18.0

BORE_DIA = 17.0
BORE_DEPTH = 12.0
SHOULDER_DIA = 12.2

MOUNT_HOLE_DIA = 4.5
MOUNT_SPACING = 40.0


def build():
    block = Part.makeBox(BLOCK_X, BLOCK_Y, BLOCK_Z, Vector(-BLOCK_X / 2, -BLOCK_Y / 2, 0))

    block = block.cut(
        Part.makeCylinder(BORE_DIA / 2, BORE_DEPTH, Vector(0, 0, BLOCK_Z - BORE_DEPTH), Vector(0, 0, 1))
    )
    block = block.cut(
        Part.makeCylinder(SHOULDER_DIA / 2, BLOCK_Z - BORE_DEPTH, Vector(0, 0, 0), Vector(0, 0, 1))
    )

    for sx in (-1, 1):
        for sy in (-1, 1):
            centre = Vector(MOUNT_SPACING / 2 * sx, MOUNT_SPACING / 2 * sy, 0)
            block = block.cut(Part.makeCylinder(MOUNT_HOLE_DIA / 2, BLOCK_Z, centre, Vector(0, 0, 1)))

    return block.removeSplitter()
