#!/usr/bin/env python3
"""Rebuild every part headless, write STEP files and the mass properties table.

Run it with python3. The script re-executes itself under freecadcmd, so the
same command works on a laptop and in CI:

    python3 tools/export_step.py
    python3 tools/export_step.py --check

--check rebuilds the parts and compares volume, mass and the interface
dimensions with the committed table. It exits 1 on any difference above the
tolerance, so a silent change to a part fails the build.
"""

import argparse
import csv
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STEP_DIR = os.path.join(ROOT, "cad", "step")
CSV_PATH = os.path.join(ROOT, "docs", "mass_properties.csv")
PARAMS_PATH = os.path.join(ROOT, "params", "joint.json")

PARTS = ["mount_plate", "bearing_housing", "shaft", "handle", "encoder_bracket"]

MASS_TOLERANCE = 0.001
INTERFACE_TOLERANCE_MM = 0.01

try:
    import FreeCAD  # noqa: F401
    INSIDE_FREECAD = True
    TOOL_LABEL = None
except ImportError:
    INSIDE_FREECAD = False
    TOOL_LABEL = None
    if shutil.which(os.environ.get("FREECADCMD", "freecadcmd")) is None:
        # No FreeCAD on this machine: run the same part scripts on CadQuery
        # (OpenCASCADE) through the shim in this folder.
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        try:
            import freecad_shim

            FreeCAD = freecad_shim.install()
            INSIDE_FREECAD = True
            TOOL_LABEL = "CadQuery (OpenCASCADE) via tools/freecad_shim.py"
        except ImportError:
            pass


def reexec_under_freecad():
    command = [os.environ.get("FREECADCMD", "freecadcmd"), os.path.abspath(__file__)]
    # freecadcmd reads anything that starts with a dash as its own option, so
    # the flag is written without dashes on the way through.
    command.extend("check" if argument == "--check" else argument for argument in sys.argv[1:])
    return subprocess.call(command)


def load_params():
    with open(PARAMS_PATH, encoding="utf-8") as handle:
        return json.load(handle)


def build_all():
    sys.path.insert(0, os.path.join(ROOT, "cad"))
    shapes = {}
    for name in PARTS:
        module = __import__(name)
        shape = module.build()
        if not shape.isValid():
            raise SystemExit("%s is not a valid solid" % name)
        if shape.Volume <= 0:
            raise SystemExit("%s has no volume" % name)
        shapes[name] = (shape, module.MATERIAL)
    return shapes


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
            out.append((surface, face.CenterOfMass))
    return out


def measure_interfaces(shapes):
    """Measure the dimensions the requirements fix, from the built geometry."""
    measured = {}

    plate = shapes["mount_plate"][0]
    pilots = [
        c
        for c in cylinders(plate)
        if abs(c.Radius - 11.0) < 1e-6 and abs(abs(c.Axis.z) - 1.0) < 1e-6
    ]
    measured["motor_pilot_diameter_mm"] = 2 * pilots[0].Radius if pilots else float("nan")

    holes = [
        c
        for c in cylinders(plate)
        if abs(c.Radius - 1.35) < 1e-6 and abs(abs(c.Axis.z) - 1.0) < 1e-6
    ]
    radii = sorted({round((c.Center.x ** 2 + c.Center.y ** 2) ** 0.5, 3) for c in holes})
    measured["motor_hole_circle_mm"] = 2 * radii[0] if radii else float("nan")
    measured["motor_hole_count"] = len(holes)

    shaft = shapes["shaft"][0]
    shaft_radii = [c.Radius for c in cylinders(shaft) if abs(abs(c.Axis.z) - 1.0) < 1e-6]
    measured["coupling_shaft_diameter_mm"] = 2 * max(shaft_radii)

    flats = [
        centre.z
        for surface, centre in planes(shaft)
        if abs(surface.Axis.y - 1.0) < 1e-6 and abs(surface.Position.y - 2.0) < 1e-6
    ]
    measured["clamp_face_distance_mm"] = max(flats) - min(flats) if len(flats) >= 2 else float("nan")

    handle = shapes["handle"][0]
    knobs = [
        c
        for c in cylinders(handle)
        if abs(c.Radius - 15.0) < 1e-6 and abs(abs(c.Axis.z) - 1.0) < 1e-6
    ]
    measured["handle_knob_diameter_mm"] = 2 * knobs[0].Radius if knobs else float("nan")

    return measured


def write_step(shapes):
    os.makedirs(STEP_DIR, exist_ok=True)
    paths = {}
    for name, (shape, _material) in shapes.items():
        path = os.path.join(STEP_DIR, name + ".step")
        shape.exportStep(path)
        paths[name] = path
    return paths


def write_csv(rows):
    os.makedirs(os.path.dirname(CSV_PATH), exist_ok=True)
    with open(CSV_PATH, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["part", "material", "volume_mm3", "mass_kg", "density_kg_m3", "tool"])
        for row in rows:
            writer.writerow(row)


def read_csv():
    with open(CSV_PATH, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def relative_error(measured, reference):
    if reference == 0:
        return abs(measured)
    return abs(measured - reference) / abs(reference)


def main():
    # freecadcmd ends the process without flushing Python stdout when it is a
    # pipe, so the table would vanish in CI. Line buffering fixes that.
    sys.stdout.reconfigure(line_buffering=True)

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare with the committed table")
    parser.add_argument("mode", nargs="?", choices=["check"], help="same as --check, for freecadcmd")
    argv = sys.argv[1:]
    # freecadcmd keeps its own name and the script path in argv, so drop them.
    if argv and os.path.abspath(argv[0]) == os.path.abspath(__file__):
        argv = argv[1:]
    elif len(argv) > 1 and os.path.abspath(argv[1]) == os.path.abspath(__file__):
        argv = argv[2:]
    args = parser.parse_args(argv)
    args.check = args.check or args.mode == "check"

    params = load_params()
    density = params["values"]["material_density_kg_m3"]["value"]
    tool = TOOL_LABEL or "FreeCAD %s" % ".".join(str(v) for v in FreeCAD.Version()[0:3])

    shapes = build_all()
    paths = write_step(shapes)

    rows = []
    for name in PARTS:
        shape, material = shapes[name]
        volume = shape.Volume
        mass = volume * density * 1e-9
        rows.append([name, material, "%.3f" % volume, "%.6f" % mass, "%.1f" % density, tool])

    measured = measure_interfaces(shapes)

    print("%-18s %14s %12s" % ("part", "volume mm3", "mass kg"))
    for row in rows:
        print("%-18s %14s %12s" % (row[0], row[2], row[3]))
    total_volume = sum(float(row[2]) for row in rows)
    total_mass = sum(float(row[3]) for row in rows)
    print("%-18s %14.3f %12.6f" % ("total", total_volume, total_mass))

    print()
    print("%-28s %12s %12s" % ("interface", "measured", "required"))
    for key, value in measured.items():
        required = params["values"].get(key, {}).get("value")
        print("%-28s %12.3f %12s" % (key, value, required))

    if not args.check:
        write_csv(rows)
        print()
        print("wrote %d STEP files to %s" % (len(paths), os.path.relpath(STEP_DIR, ROOT)))
        print("wrote %s" % os.path.relpath(CSV_PATH, ROOT))
        return 0

    failures = []

    committed = {row["part"]: row for row in read_csv()}
    for row in rows:
        name, _material, volume, mass = row[0], row[1], float(row[2]), float(row[3])
        if name not in committed:
            failures.append("%s is not in the committed table" % name)
            continue
        old_volume = float(committed[name]["volume_mm3"])
        old_mass = float(committed[name]["mass_kg"])
        if relative_error(volume, old_volume) > MASS_TOLERANCE:
            failures.append(
                "%s volume %.3f against committed %.3f" % (name, volume, old_volume)
            )
        if relative_error(mass, old_mass) > MASS_TOLERANCE:
            failures.append("%s mass %.6f against committed %.6f" % (name, mass, old_mass))

    for key, value in measured.items():
        required = params["values"].get(key, {}).get("value")
        if required is None:
            continue
        if abs(value - required) > INTERFACE_TOLERANCE_MM:
            failures.append("%s measured %.3f, required %s" % (key, value, required))

    for name, path in paths.items():
        if os.path.getsize(path) < 1000:
            failures.append("%s is too small to be a STEP file" % name)

    print()
    if failures:
        for failure in failures:
            print("FAIL %s" % failure)
        return 1
    print("PASS rebuild matches the committed table within %.1f percent" % (MASS_TOLERANCE * 100))
    return 0


# freecadcmd runs this file with __name__ set to the module name, not "__main__",
# so the entry point cannot use the usual guard.
if INSIDE_FREECAD:
    sys.exit(main())
else:
    sys.exit(reexec_under_freecad())
