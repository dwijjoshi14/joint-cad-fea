"""Motor mount plate, 6061-T6, 100 x 100 x 8 mm.

The motor sits on the top face (z = 0) with its pilot in the 22 mm bore and
four M2.5 screws on the 32 mm bolt circle. Four M4 standoffs carry the bearing
housing, and four M5 screws fix the plate to a bench frame.
"""

import math

import Part
from FreeCAD import Vector

MATERIAL = "6061-T6"

PLATE_X = 100.0
PLATE_Y = 100.0
PLATE_T = 8.0

PILOT_DIA = 22.0
MOTOR_HOLE_DIA = 2.7
MOTOR_HOLE_CIRCLE = 32.0
MOTOR_HOLE_COUNT = 4

STANDOFF_HOLE_DIA = 4.5
STANDOFF_SPACING = 40.0

FRAME_HOLE_DIA = 5.5
FRAME_SPACING = 80.0


def build():
    plate = Part.makeBox(PLATE_X, PLATE_Y, PLATE_T, Vector(-PLATE_X / 2, -PLATE_Y / 2, 0))

    plate = plate.cut(Part.makeCylinder(PILOT_DIA / 2, PLATE_T, Vector(0, 0, 0), Vector(0, 0, 1)))

    for i in range(MOTOR_HOLE_COUNT):
        angle = math.radians(360.0 / MOTOR_HOLE_COUNT * i)
        centre = Vector(
            MOTOR_HOLE_CIRCLE / 2 * math.cos(angle),
            MOTOR_HOLE_CIRCLE / 2 * math.sin(angle),
            0,
        )
        plate = plate.cut(Part.makeCylinder(MOTOR_HOLE_DIA / 2, PLATE_T, centre, Vector(0, 0, 1)))

    for sx in (-1, 1):
        for sy in (-1, 1):
            centre = Vector(STANDOFF_SPACING / 2 * sx, STANDOFF_SPACING / 2 * sy, 0)
            plate = plate.cut(Part.makeCylinder(STANDOFF_HOLE_DIA / 2, PLATE_T, centre, Vector(0, 0, 1)))

    for sx in (-1, 1):
        for sy in (-1, 1):
            centre = Vector(FRAME_SPACING / 2 * sx, FRAME_SPACING / 2 * sy, 0)
            plate = plate.cut(Part.makeCylinder(FRAME_HOLE_DIA / 2, PLATE_T, centre, Vector(0, 0, 1)))

    return plate.removeSplitter()
