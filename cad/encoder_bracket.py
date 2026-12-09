"""Encoder bracket, 6061-T6, 3 mm plate.

An L bracket. The foot bolts to the bearing housing, the leg holds an AS5600
module over a diametric magnet on the shaft end. Two 2.2 mm holes take M2
screws, and the 6.4 mm hole clears the shaft.
"""

import Part
from FreeCAD import Vector

MATERIAL = "6061-T6"

FOOT_X = 40.0
FOOT_Y = 30.0
PLATE_T = 3.0

LEG_HEIGHT = 25.0

SENSOR_HOLE_DIA = 2.2
SENSOR_HOLE_SPACING = 12.0

SHAFT_CLEARANCE_DIA = 6.4


def build():
    foot = Part.makeBox(FOOT_X, FOOT_Y, PLATE_T, Vector(-FOOT_X / 2, -FOOT_Y / 2, 0))

    leg = Part.makeBox(PLATE_T, FOOT_Y, LEG_HEIGHT, Vector(FOOT_X / 2 - PLATE_T, -FOOT_Y / 2, 0))

    bracket = foot.fuse(leg)

    bracket = bracket.cut(
        Part.makeCylinder(SHAFT_CLEARANCE_DIA / 2, PLATE_T, Vector(0, 0, 0), Vector(0, 0, 1))
    )

    for sy in (-1, 1):
        centre = Vector(FOOT_X / 2 - PLATE_T / 2, SENSOR_HOLE_SPACING / 2 * sy, 0)
        bracket = bracket.cut(
            Part.makeCylinder(SENSOR_HOLE_DIA / 2, LEG_HEIGHT, centre, Vector(0, 0, 1))
        )

    return bracket.removeSplitter()
