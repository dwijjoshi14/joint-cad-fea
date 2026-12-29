"""Stage 2 assembly: the five parts in one frame, plus two reference envelopes.

Global frame: the joint axis is Z, z = 0 is the motor flange face, +Z points
from the motor to the handle.

    motor body        z -36.0 ... 0.0      reference envelope
    mount plate       z   0.0 ... 8.0      fixed
    standoffs         z   8.0 ... 40.0     hardware, not drawn
    coupling          z   9.0 ... 39.0     reference envelope, turns with the shaft
    bearing housing   z  40.0 ... 58.0     fixed
    encoder bracket   z  40.0 ... 65.0     fixed, foot on the housing top face
    shaft             z  19.0 ... 89.0     moving
    handle hub        z  64.0 ... 84.0     moving
    knob              z  34.0 ... 114.0    moving

The placement numbers are derived from the part scripts and the measured motor
interface, not typed. A part that gets longer moves the assembly instead of
silently overlapping its neighbours.

Why the standoff is 32 mm: the coupling must clamp the lower shaft flat, so its
top face must reach the top of that flat at z = 39.0. The housing shoulder bore
is 12.2 mm, smaller than the 20 mm coupling, so the coupling cannot enter the
housing. A 32 mm standoff leaves 1.0 mm from the coupling to the plate face and
1.0 mm to the housing face, and it puts the 12 mm bearing zone on the shaft
between 27 and 39 mm, inside the 20 to 50 mm window between the two clamp
faces.
"""

import Part
from FreeCAD import Placement, Rotation, Vector

import bearing_housing
import encoder_bracket
import handle
import mount_plate
import shaft

PARTS = ("mount_plate", "bearing_housing", "shaft", "handle", "encoder_bracket")

# Design choices with no datasheet behind them. Each one is stated in
# docs/assembly.md with the reason it has this value.
STANDOFF_LENGTH_MM = 32.0
END_GAP_MM = 0.5
COUPLING_OUTSIDE_DIAMETER_MM = 20.0
COUPLING_END_CLEARANCE_MM = 1.0
MINIMUM_CLEARANCE_MM = 0.2
SWEEP_STEP_DEG = 15.0

# Measured motor interface, copied from params/joint.json.
MOTOR_BODY_DIAMETER_MM = 39.9
MOTOR_LENGTH_MM = 36.0
MOTOR_PILOT_DIAMETER_MM = 22.0
MOTOR_PILOT_DEPTH_MM = 0.75
MOTOR_SHAFT_DIAMETER_MM = 6.0
MOTOR_SHAFT_LENGTH_MM = 18.5

PLATE_Z = 0.0
HOUSING_Z = mount_plate.PLATE_T + STANDOFF_LENGTH_MM
SHAFT_Z = MOTOR_SHAFT_LENGTH_MM + END_GAP_MM
BEARING_LOCAL_START_MM = (
    HOUSING_Z
    + (bearing_housing.BLOCK_Z - bearing_housing.BORE_DEPTH)
    - SHAFT_Z
)
HANDLE_Z = SHAFT_Z + (shaft.FLAT_CENTRE_2 - handle.HUB_LENGTH / 2.0)
BRACKET_Z = HOUSING_Z
COUPLING_BOTTOM_Z = mount_plate.PLATE_T + COUPLING_END_CLEARANCE_MM
COUPLING_TOP_Z = SHAFT_Z + shaft.FLAT_CENTRE_1 + shaft.FLAT_LENGTH / 2.0
COUPLING_LENGTH_MM = COUPLING_TOP_Z - COUPLING_BOTTOM_Z


def _placed(shape, z):
    moved = shape.copy()
    moved.Placement = Placement(Vector(0.0, 0.0, z), Rotation())
    return moved


def place(part_shapes):
    """Put the five parts in the assembly frame."""
    return {
        "mount_plate": _placed(part_shapes["mount_plate"], PLATE_Z),
        "bearing_housing": _placed(part_shapes["bearing_housing"], HOUSING_Z),
        "shaft": _placed(part_shapes["shaft"], SHAFT_Z),
        "handle": _placed(part_shapes["handle"], HANDLE_Z),
        "encoder_bracket": _placed(part_shapes["encoder_bracket"], BRACKET_Z),
    }


def motor_envelope():
    """The motor as a solid, built from the interface measured on the vendor STEP.

    This is not the vendor model and it is not hardware. It is a cylinder at the
    measured sizes, so the clearance check has something to check against.
    """
    body = Part.makeCylinder(
        MOTOR_BODY_DIAMETER_MM / 2.0,
        MOTOR_LENGTH_MM,
        Vector(0.0, 0.0, -MOTOR_LENGTH_MM),
        Vector(0.0, 0.0, 1.0),
    )
    pilot = Part.makeCylinder(
        MOTOR_PILOT_DIAMETER_MM / 2.0,
        MOTOR_PILOT_DEPTH_MM,
        Vector(0.0, 0.0, 0.0),
        Vector(0.0, 0.0, 1.0),
    )
    stem = Part.makeCylinder(
        MOTOR_SHAFT_DIAMETER_MM / 2.0,
        MOTOR_SHAFT_LENGTH_MM,
        Vector(0.0, 0.0, 0.0),
        Vector(0.0, 0.0, 1.0),
    )
    return body.fuse(pilot).fuse(stem)


def coupling_envelope():
    """A rigid clamp coupling, 20 mm outside, 6 mm bore, clamped on both shafts."""
    body = Part.makeCylinder(
        COUPLING_OUTSIDE_DIAMETER_MM / 2.0,
        COUPLING_LENGTH_MM,
        Vector(0.0, 0.0, COUPLING_BOTTOM_Z),
        Vector(0.0, 0.0, 1.0),
    )
    bore = Part.makeCylinder(
        MOTOR_SHAFT_DIAMETER_MM / 2.0,
        COUPLING_LENGTH_MM,
        Vector(0.0, 0.0, COUPLING_BOTTOM_Z - 0.1),
        Vector(0.0, 0.0, 1.0),
    )
    return body.cut(bore)


def build_all(part_shapes):
    placed = place(part_shapes)
    placed["motor"] = motor_envelope()
    placed["coupling"] = coupling_envelope()
    return placed


# A mate is either a face contact or a fit. Both must close to zero. A pair that
# is not in this list is a clearance pair, and it must keep 0.2 mm.
CONTACT_MATES = (
    ("mount_plate", "motor", "motor flange face on the plate bottom face"),
    ("mount_plate", "motor", "22 mm pilot in the 22 H7 plate bore"),
    ("bearing_housing", "encoder_bracket", "bracket foot on the housing top face"),
    ("handle", "shaft", "handle hub bore 6 on the shaft"),
    ("shaft", "coupling", "coupling bore 6 on the shaft, lower clamp face"),
    ("motor", "coupling", "coupling bore 6 on the motor shaft"),
)

# Pairs that must not touch, and the reason each one is on the list.
CLEARANCE_PAIRS = (
    ("shaft", "mount_plate", "shaft through the 22 mm plate bore"),
    ("shaft", "bearing_housing", "shaft inside the 12.2 mm shoulder bore"),
    ("shaft", "encoder_bracket", "shaft in the 6.4 mm bracket foot hole"),
    ("shaft", "motor", "shaft end to motor shaft end, 0.5 mm apart"),
    ("coupling", "mount_plate", "coupling to the plate top face and bore edge"),
    ("coupling", "bearing_housing", "coupling top face to the housing bottom face"),
    ("coupling", "encoder_bracket", "coupling to the bracket foot"),
    ("handle", "mount_plate", "knob underside to the plate top face"),
    ("handle", "bearing_housing", "arm and hub to the housing"),
    ("handle", "encoder_bracket", "arm to the bracket leg"),
    ("handle", "motor", "handle to the motor body"),
    ("mount_plate", "bearing_housing", "plate top face to the housing bottom face"),
    ("mount_plate", "encoder_bracket", "plate to the bracket leg"),
    ("bearing_housing", "motor", "housing to the motor body"),
    ("encoder_bracket", "motor", "bracket to the motor body"),
)


def _distance(a, b):
    return a.distToShape(b)[0]


def _rotated(shape, angle_deg):
    moved = shape.copy()
    moved.rotate(Vector(0.0, 0.0, 0.0), Vector(0.0, 0.0, 1.0), angle_deg)
    return moved


def check_mates(solids):
    rows = []
    for a, b, note in CONTACT_MATES:
        rows.append((a, b, "contact", _distance(solids[a], solids[b]), note))
    return rows


def check_clearances(solids, step_deg=SWEEP_STEP_DEG):
    """Minimum distance for every non contact pair, over a full turn of the handle."""
    steps = int(round(360.0 / step_deg))
    rows = []
    for a, b, note in CLEARANCE_PAIRS:
        worst = None
        for index in range(steps):
            angle = step_deg * index
            first = _rotated(solids[a], angle) if a == "handle" else solids[a]
            second = _rotated(solids[b], angle) if b == "handle" else solids[b]
            value = _distance(first, second)
            worst = value if worst is None else min(worst, value)
        rows.append((a, b, "clearance", worst, note))
    return rows, steps


def bom(part_masses):
    """Bill of materials. Mass is only stated for the parts this repo builds."""
    rows = [
        ("mount_plate", 1, "100 x 100 x 8 mm, 6061-T6", "machined", part_masses),
        ("bearing_housing", 1, "50 x 50 x 18 mm, 6061-T6", "machined", part_masses),
        ("shaft", 1, "6 h6 x 70 mm, 6061-T6", "machined", part_masses),
        ("handle", 1, "hub 20 mm, arm 60 mm, knob 30 x 80 mm, 6061-T6", "machined", part_masses),
        ("encoder_bracket", 1, "3 mm plate, 6061-T6", "machined", part_masses),
        ("bearing", 2, "606, 6 x 17 x 6 mm", "hardware", None),
        ("standoff", 4, "M4 x 32 mm, male female", "hardware", None),
        ("screw", 4, "M4 x 8 mm, housing to standoff", "hardware", None),
        ("screw", 4, "M5 x 20 mm, plate to bench frame", "hardware", None),
        ("screw", 4, "M2.5 x 8 mm, motor to plate", "hardware", None),
        ("screw", 2, "M2 x 8 mm, sensor board", "hardware", None),
        ("coupling", 1, "rigid clamp, 6 to 6 mm, 20 mm outside, 30 mm long", "hardware", None),
        ("encoder", 1, "AS5600 module and diametric magnet", "hardware", None),
        ("motor", 1, "maxon EC-i 40, 70 W, 36 V, part 496655", "hardware", None),
    ]
    out = []
    for item, qty, spec, kind, masses in rows:
        mass = ""
        if masses is not None:
            mass = "%.6f" % masses[item]
        out.append((item, qty, spec, kind, mass))
    return out


def _solids(shape):
    # A boolean operation returns a Compound, a part script returns a Solid.
    if shape.ShapeType == "Compound":
        return list(shape.Solids)
    return [shape]


def axis_inertia(shape, density_kg_mm3):
    """Moment of inertia about the global Z axis, in kg m2.

    MatrixOfInertia is the volume integral about the centre of mass, in mm5.
    Density in kg/mm3 turns it into kg mm2, and 1e-6 turns that into kg m2.
    The parallel axis term adds the mm2 offset of each centre of mass.
    """
    total = 0.0
    for solid in _solids(shape):
        centre = solid.CenterOfMass
        total += solid.MatrixOfInertia.A33 + solid.Volume * (centre.x ** 2 + centre.y ** 2)
    return total * density_kg_mm3 * 1e-6


def centre_of_mass(shape):
    volume = 0.0
    x = y = 0.0
    for solid in _solids(shape):
        centre = solid.CenterOfMass
        volume += solid.Volume
        x += solid.Volume * centre.x
        y += solid.Volume * centre.y
    return (x / volume, y / volume)


def moving_inertia(solids, density_kg_mm3):
    """Moment of inertia about the joint axis, for the drawn moving parts."""
    out = {
        "shaft": axis_inertia(solids["shaft"], density_kg_mm3),
        "handle": axis_inertia(solids["handle"], density_kg_mm3),
        "coupling": axis_inertia(solids["coupling"], density_kg_mm3),
    }
    out["moving"] = out["shaft"] + out["handle"]
    out["handle_centre_mm"] = centre_of_mass(solids["handle"])
    return out
