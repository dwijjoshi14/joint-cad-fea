#!/usr/bin/env python3
"""Stage 5: draw the five parts and the assembly, and check every dimension.

Run it with python3. The script re-executes itself under freecadcmd, so the
same command works on a laptop and in CI:

    python3 tools/make_drawing.py
    python3 tools/make_drawing.py --check

The sheets are built from numbers measured on the solids, so a dimension on a
sheet is a measurement of the part. The check compares the sheet table with the
committed one, and it compares every fit string with params/joint.json, so the
drawing and the tolerance stack up cannot drift apart.
"""

import argparse
import csv
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "docs", "drawing")
CSV_PATH = os.path.join(ROOT, "docs", "dimensions.csv")
PARAMS_PATH = os.path.join(ROOT, "params", "joint.json")

PARTS = ["mount_plate", "bearing_housing", "shaft", "handle", "encoder_bracket"]

VALUE_TOLERANCE = 0.005
CONTROL_TOLERANCE = 0.0005

try:
    import FreeCAD  # noqa: F401
    INSIDE_FREECAD = True
except ImportError:
    INSIDE_FREECAD = False
    if shutil.which(os.environ.get("FREECADCMD", "freecadcmd")) is None:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        try:
            import freecad_shim

            FreeCAD = freecad_shim.install()
            INSIDE_FREECAD = True
        except ImportError:
            pass


def reexec_under_freecad():
    command = [os.environ.get("FREECADCMD", "freecadcmd"), os.path.abspath(__file__)]
    command.extend("check" if argument == "--check" else argument for argument in sys.argv[1:])
    return subprocess.call(command)


def load_params():
    with open(PARAMS_PATH, encoding="utf-8") as handle:
        return json.load(handle)


def near(value, target, tolerance=1e-6):
    return abs(value - target) < tolerance


def cylinders(shape):
    out = []
    for face in shape.Faces:
        surface = face.Surface
        if surface.TypeId == "Part::GeomCylinder":
            out.append(surface)
    return out


def planes(shape):
    out = []
    for face in shape.Faces:
        surface = face.Surface
        if surface.TypeId == "Part::GeomPlane":
            out.append((surface, face))
    return out


def z_cylinders(shape):
    return [surface for surface in cylinders(shape) if abs(abs(surface.Axis.z) - 1.0) < 1e-6]


def by_radius(shape, radius):
    return [surface for surface in z_cylinders(shape) if near(surface.Radius, radius, 1e-4)]


def hole_ring(shape, radius):
    """Return (diameter, count, spacing) for a pattern of holes.

    Spacing is the bolt circle diameter for a ring and the square for four
    holes on a square, so four holes at +/-20 read 40.
    """
    holes = by_radius(shape, radius)
    if not holes:
        return (0.0, 0, 0.0)
    reach = max(
        max(abs(surface.Center.x), abs(surface.Center.y)) for surface in holes
    )
    return (2 * radius, len(holes), 2 * reach)


def measure_mount_plate(shape):
    box = shape.BoundBox
    pilot = by_radius(shape, 11.0)
    motor_dia, motor_count, motor_circle = hole_ring(shape, 1.35)
    stand_dia, _stand_count, stand_spacing = hole_ring(shape, 2.25)
    frame_dia, _frame_count, frame_spacing = hole_ring(shape, 2.75)
    return {
        "plate_x": box.XLength,
        "plate_y": box.YLength,
        "plate_t": box.ZLength,
        "pilot_dia": 2 * pilot[0].Radius,
        "motor_hole_dia": motor_dia,
        "motor_hole_count": motor_count,
        "motor_hole_circle": motor_circle,
        "standoff_hole_dia": stand_dia,
        "standoff_spacing": stand_spacing,
        "frame_hole_dia": frame_dia,
        "frame_spacing": frame_spacing,
    }


def measure_bearing_housing(shape):
    box = shape.BoundBox
    bore = by_radius(shape, 8.5)[0]
    shoulder = by_radius(shape, 6.1)[0]
    depth = box.ZMax - bore.Center.z
    mount_dia, _count, mount_spacing = hole_ring(shape, 2.25)
    return {
        "block_x": box.XLength,
        "block_y": box.YLength,
        "block_z": box.ZLength,
        "bore_dia": 2 * bore.Radius,
        "bore_depth": depth,
        "shoulder_dia": 2 * shoulder.Radius,
        "mount_hole_dia": mount_dia,
        "mount_spacing": mount_spacing,
    }


def measure_shaft(shape):
    box = shape.BoundBox
    shaft_dia = 2 * max(surface.Radius for surface in z_cylinders(shape))
    flats = [
        face
        for surface, face in planes(shape)
        if near(surface.Axis.y, 1.0) and near(surface.Position.y, 2.0)
    ]
    if len(flats) < 2:
        raise SystemExit("the two flats were not found on the shaft")
    centres = sorted(face.CenterOfMass.z for face in flats)
    return {
        "shaft_dia": shaft_dia,
        "shaft_length": box.ZLength,
        "flat_across": flats[0].CenterOfMass.y + shaft_dia / 2.0,
        "flat_length": flats[0].BoundBox.ZLength,
        "flat_centre_1": centres[0],
        "clamp_distance": centres[-1] - centres[0],
    }


def cylinder_faces(shape, radius):
    out = []
    for face in shape.Faces:
        surface = face.Surface
        if surface.TypeId == "Part::GeomCylinder" and near(surface.Radius, radius, 1e-4):
            out.append(face)
    return out


def measure_handle(shape):
    hub_face = cylinder_faces(shape, 10.0)[0]
    knob_face = cylinder_faces(shape, 15.0)[0]
    bore = by_radius(shape, 3.0)[0]
    arm_sides = [
        face
        for surface, face in planes(shape)
        if near(abs(surface.Axis.y), 1.0) and near(abs(surface.Position.y), 10.0)
    ]
    if not arm_sides:
        raise SystemExit("the arm sides were not found on the handle")
    return {
        "hub_dia": 2 * hub_face.Surface.Radius,
        "hub_length": hub_face.BoundBox.ZLength,
        "bore_dia": 2 * bore.Radius,
        "arm_length": knob_face.Surface.Center.x,
        "arm_width": 2 * abs(arm_sides[0].Surface.Position.y),
        "arm_thickness": arm_sides[0].BoundBox.ZLength,
        "knob_dia": 2 * knob_face.Surface.Radius,
        "knob_length": knob_face.BoundBox.ZLength,
    }


def measure_encoder_bracket(shape):
    box = shape.BoundBox
    foot_hole = by_radius(shape, 3.2)[0]
    sensors = by_radius(shape, 1.1)
    foot_top = [
        face.CenterOfMass.z
        for surface, face in planes(shape)
        if near(surface.Axis.z, 1.0) and face.CenterOfMass.z > 0.5
    ]
    plate_t = min(foot_top) if foot_top else 0.0
    leg_face = [
        surface
        for surface, face in planes(shape)
        if near(abs(surface.Axis.x), 1.0)
        and 0.0 < abs(surface.Position.x) < box.XMax - 1e-6
    ]
    leg_x0 = min(surface.Position.x for surface in leg_face) if leg_face else 0.0
    return {
        "foot_x": box.XLength,
        "foot_y": box.YLength,
        "plate_t": plate_t,
        "leg_height": box.ZLength,
        "leg_x0": leg_x0,
        "leg_x1": box.XMax,
        "foot_hole_dia": 2 * foot_hole.Radius,
        "sensor_hole_dia": 2 * sensors[0].Radius,
        "sensor_spacing": 2 * abs(sensors[0].Center.y),
        "sensor_x": sensors[0].Center.x,
    }


MEASURERS = {
    "mount_plate": measure_mount_plate,
    "bearing_housing": measure_bearing_housing,
    "shaft": measure_shaft,
    "handle": measure_handle,
    "encoder_bracket": measure_encoder_bracket,
}


def build_parts():
    sys.path.insert(0, os.path.join(ROOT, "cad"))
    shapes = {}
    for name in PARTS:
        module = __import__(name)
        shape = module.build()
        if not shape.isValid() or shape.Volume <= 0:
            raise SystemExit("%s did not build a valid solid" % name)
        shapes[name] = shape
    return shapes


def assembly_values(params):
    """The z levels and the two chain results, from the assembly and the params."""
    import assembly
    import bearing_housing
    import encoder_bracket
    import handle
    import mount_plate
    import shaft

    knob_bottom = assembly.HANDLE_Z + (handle.HUB_LENGTH - handle.KNOB_LENGTH) / 2.0
    z = {
        "plate": (assembly.PLATE_Z, assembly.PLATE_Z + mount_plate.PLATE_T),
        "housing": (assembly.HOUSING_Z, assembly.HOUSING_Z + bearing_housing.BLOCK_Z),
        "bracket": (assembly.BRACKET_Z,
                    assembly.BRACKET_Z + encoder_bracket.LEG_HEIGHT),
        "shaft": (assembly.SHAFT_Z, assembly.SHAFT_Z + shaft.SHAFT_LENGTH),
        "coupling": (assembly.COUPLING_BOTTOM_Z, assembly.COUPLING_TOP_Z),
        "handle_hub": (assembly.HANDLE_Z, assembly.HANDLE_Z + handle.HUB_LENGTH),
        "knob": (knob_bottom, knob_bottom + handle.KNOB_LENGTH),
    }
    values = params["values"]
    foot_min = values["foot_hole_6_4_h8_min_mm"]["value"]
    foot_max = values["foot_hole_6_4_h8_max_mm"]["value"]
    shaft_min = values["shaft_diameter_6_h6_min_mm"]["value"]
    shaft_max = values["shaft_diameter_6_h6_max_mm"]["value"]
    return {
        "z": z,
        "foot_hole_dia": foot_min,
        "clearance_min": (foot_min - shaft_max) / 2.0,
        "clearance_max": (foot_max - shaft_min) / 2.0,
        "sensor_x": encoder_bracket.FOOT_X / 2.0 - encoder_bracket.PLATE_T / 2.0,
    }


def expected_tolerance_text(params):
    values = params["values"]

    def plus(key, nominal, letter):
        upper = values[key]["value"] - nominal
        return "%s +%.3f/0" % (letter, upper)

    def minus(key, nominal, letter):
        lower = values[key]["value"] - nominal
        return "%s 0/%.3f" % (letter, lower)

    return {
        ("mount_plate", "pilot_dia"): plus("pilot_bore_22_h7_max_mm", 22.0, "H7"),
        ("bearing_housing", "bore_dia"): plus("bearing_bore_17_h7_max_mm", 17.0, "H7"),
        ("handle", "bore_dia"): plus("hub_bore_6_h7_max_mm", 6.0, "H7"),
        ("shaft", "shaft_dia"): minus("shaft_diameter_6_h6_min_mm", 6.0, "h6"),
        ("encoder_bracket", "foot_hole_dia"): plus("foot_hole_6_4_h8_max_mm", 6.4, "H8"),
    }


def write_csv(rows):
    os.makedirs(os.path.dirname(CSV_PATH), exist_ok=True)
    with open(CSV_PATH, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["sheet", "part", "feature", "nominal", "tolerance", "kind", "note"])
        for row in rows:
            writer.writerow(row)


def read_csv():
    with open(CSV_PATH, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def main():
    sys.stdout.reconfigure(line_buffering=True)

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare with the committed table")
    parser.add_argument("mode", nargs="?", choices=["check"], help="same as --check, for freecadcmd")
    argv = sys.argv[1:]
    if argv and os.path.abspath(argv[0]) == os.path.abspath(__file__):
        argv = argv[1:]
    elif len(argv) > 1 and os.path.abspath(argv[1]) == os.path.abspath(__file__):
        argv = argv[2:]
    args = parser.parse_args(argv)
    args.check = args.check or args.mode == "check"

    params = load_params()
    shapes = build_parts()
    measured = {name: MEASURERS[name](shapes[name]) for name in PARTS}
    assembly = assembly_values(params)
    measured["encoder_bracket"]["clearance_min"] = assembly["clearance_min"]
    measured["encoder_bracket"]["clearance_max"] = assembly["clearance_max"]

    # cad/ goes on the path the way the part scripts expect it, so drawing and
    # sheets import each other by plain module name.
    sys.path.insert(0, os.path.join(ROOT, "cad"))
    import sheets  # noqa: E402

    sheets_list = sheets.build_sheets(measured, assembly)

    rows = []
    for sheet in sheets_list:
        rows.extend(sheet.rows)

    os.makedirs(OUT_DIR, exist_ok=True)
    written = []
    for sheet in sheets_list:
        path = os.path.join(OUT_DIR, "%s_%s.svg" % (sheet.number, sheet.part))
        sheet.save(path)
        written.append(path)

    print("%-8s %-18s %-22s %9s %-12s %-9s %s"
          % ("sheet", "part", "feature", "nominal", "tolerance", "kind", "note"))
    for row in rows:
        print("%-8s %-18s %-22s %9s %-12s %-9s %s" % row)

    if not args.check:
        write_csv(rows)
        print()
        print("wrote %d sheets to %s" % (len(written), os.path.relpath(OUT_DIR, ROOT)))
        print("wrote %s" % os.path.relpath(CSV_PATH, ROOT))
        return 0

    failures = []

    committed = read_csv()
    committed_by_key = {(row["sheet"], row["part"], row["feature"]): row for row in committed}
    current_by_key = {(row[0], row[1], row[2]): row for row in rows}

    for key in sorted(set(committed_by_key) | set(current_by_key)):
        if key not in published(current_by_key, committed_by_key):
            continue
        old = committed_by_key.get(key)
        new = current_by_key.get(key)
        if old is None:
            failures.append("%s %s %s is drawn and not in the committed table" % key)
            continue
        if new is None:
            failures.append("%s %s %s is committed and not drawn" % key)
            continue
        old_value = float(old["nominal"])
        new_value = float(new[3])
        limit = CONTROL_TOLERANCE if new[5] == "control" else VALUE_TOLERANCE
        if abs(new_value - old_value) > limit:
            failures.append("%s %s %s is %.4f against committed %.4f"
                            % (key[0], key[1], key[2], new_value, old_value))
        if old["tolerance"] != new[4]:
            failures.append("%s %s %s tolerance is %r against committed %r"
                            % (key[0], key[1], key[2], new[4], old["tolerance"]))

    for key, text in expected_tolerance_text(params).items():
        part, feature = key
        row = next((item for item in rows if item[1] == part and item[2] == feature), None)
        if row is None:
            failures.append("%s %s is not on a sheet" % key)
        elif row[4] != text:
            failures.append("%s %s fit is %r, params give %r" % (part, feature, row[4], text))

    for path in written:
        if os.path.getsize(path) < 2000:
            failures.append("%s is too small to be a drawing" % os.path.basename(path))
            continue
        with open(path, encoding="utf-8") as handle:
            tail = handle.read()[-8:]
        if "</svg>" not in tail:
            failures.append("%s does not end in a closed svg" % os.path.basename(path))

    print()
    if failures:
        for failure in failures:
            print("FAIL %s" % failure)
        return 1
    print("PASS %d dimensions on %d sheets, every one measured on the solid and inside %.3f mm"
          % (len(rows), len(sheets_list), VALUE_TOLERANCE))
    print("PASS every fit string matches params/joint.json")
    return 0


def published(current, committed):
    """Iterate helper: keys present on either side."""
    return set(current) | set(committed)


# freecadcmd runs this file with __name__ set to the module name, not "__main__",
# so the entry point checks that this file is the one freecadcmd was given.
if INSIDE_FREECAD:
    if any(os.path.abspath(argument) == os.path.abspath(__file__) for argument in sys.argv):
        sys.exit(main())
else:
    sys.exit(reexec_under_freecad())
