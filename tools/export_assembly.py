#!/usr/bin/env python3
"""Put the five parts in one assembly, check the mates and the clearances, write
the BOM and the inertia, and compare all of it with the committed files.

Run it with python3. It re-executes itself under freecadcmd:

    python3 tools/export_assembly.py
    python3 tools/export_assembly.py check

--check rebuilds the assembly and fails the build if a mate stops closing, a
clearance drops under 0.2 mm, the BOM changes, or the inertia moves.
"""

import argparse
import csv
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STEP_PATH = os.path.join(ROOT, "cad", "step", "assembly.step")
BOM_PATH = os.path.join(ROOT, "docs", "bom.csv")
CLEARANCE_PATH = os.path.join(ROOT, "docs", "clearances.csv")
PARAMS_PATH = os.path.join(ROOT, "params", "joint.json")

PARTS = ["mount_plate", "bearing_housing", "shaft", "handle", "encoder_bracket"]

CONTACT_TOLERANCE_MM = 0.001
CLEARANCE_TOLERANCE_MM = 0.001
INERTIA_TOLERANCE = 0.01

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
    command.extend("check" if argument == "--check" else argument for argument in sys.argv[1:])
    return subprocess.call(command)


def load_params():
    with open(PARAMS_PATH, encoding="utf-8") as handle:
        return json.load(handle)


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(header)
        for row in rows:
            writer.writerow(row)


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def relative_error(measured, reference):
    if reference == 0:
        return abs(measured)
    return abs(measured - reference) / abs(reference)


def main():
    sys.stdout.reconfigure(line_buffering=True)

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare with the committed files")
    parser.add_argument("mode", nargs="?", choices=["check"], help="same as --check, for freecadcmd")
    argv = sys.argv[1:]
    if argv and os.path.abspath(argv[0]) == os.path.abspath(__file__):
        argv = argv[1:]
    elif len(argv) > 1 and os.path.abspath(argv[1]) == os.path.abspath(__file__):
        argv = argv[2:]
    args = parser.parse_args(argv)
    args.check = args.check or args.mode == "check"

    sys.path.insert(0, os.path.join(ROOT, "cad"))
    import assembly
    import Part

    params = load_params()
    values = params["values"]
    density = values["material_density_kg_m3"]["value"] / 1e9
    tool = TOOL_LABEL or "FreeCAD %s" % ".".join(str(v) for v in FreeCAD.Version()[0:3])

    part_shapes = {}
    for name in PARTS:
        module = __import__(name)
        shape = module.build()
        if not shape.isValid():
            raise SystemExit("%s is not a valid solid" % name)
        part_shapes[name] = shape

    solids = assembly.build_all(part_shapes)

    masses = {name: part_shapes[name].Volume * density for name in PARTS}
    misplaced = [name for name in PARTS if not solids[name].isValid()]
    if misplaced:
        raise SystemExit("placed shape is not valid: %s" % ", ".join(misplaced))

    print("assembly frame, z = 0 at the motor flange face")
    print("  plate %.1f, housing %.1f, shaft %.1f, handle %.1f, bracket %.1f" % (
        assembly.PLATE_Z,
        assembly.HOUSING_Z,
        assembly.SHAFT_Z,
        assembly.HANDLE_Z,
        assembly.BRACKET_Z,
    ))
    print("  bearing zone on the shaft %.1f to %.1f mm" % (
        assembly.BEARING_LOCAL_START_MM,
        assembly.BEARING_LOCAL_START_MM + (assembly.bearing_housing.BLOCK_Z - assembly.bearing_housing.BORE_DEPTH),
    ))
    print("  coupling %.1f to %.1f mm, %.1f mm long" % (
        assembly.COUPLING_BOTTOM_Z,
        assembly.COUPLING_TOP_Z,
        assembly.COUPLING_LENGTH_MM,
    ))
    print("  overall height to the knob top %.1f mm" % (
        assembly.HANDLE_Z + (assembly.handle.HUB_LENGTH - assembly.handle.KNOB_LENGTH) / 2.0
        + assembly.handle.KNOB_LENGTH
    ))

    mate_rows = assembly.check_mates(solids)
    print()
    print("%-16s %-16s %8s  %s" % ("mate", "with", "mm", "feature"))
    for a, b, _kind, value, note in mate_rows:
        print("%-16s %-16s %8.4f  %s" % (a, b, value, note))

    clearance_rows, steps = assembly.check_clearances(solids, assembly.SWEEP_STEP_DEG)
    print()
    print("%-16s %-16s %8s  %s" % ("clear of", "with", "min mm", "over %d positions" % steps))
    for a, b, _kind, value, note in clearance_rows:
        print("%-16s %-16s %8.3f  %s" % (a, b, value, note))

    inertia = assembly.moving_inertia(solids, density)
    assumed = values["hand_inertia_kg_m2"]["value"]
    print()
    print("moving inertia about the joint axis, kg m2")
    print("  shaft    %.12f" % inertia["shaft"])
    print("  handle   %.12f  (centre of mass at x %.2f, y %.2f mm)" % (
        inertia["handle"], inertia["handle_centre_mm"][0], inertia["handle_centre_mm"][1]
    ))
    print("  coupling %.12f  (envelope only, not part of the total)" % inertia["coupling"])
    print("  total    %.12f" % inertia["moving"])
    print("  control model hand_inertia %.8f, so the drawn handle is %.2f times it" % (
        assumed, inertia["moving"] / assumed
    ))

    bom_rows = assembly.bom(masses)
    machined_mass = sum(masses[name] for name in PARTS)
    print()
    print("%-16s %4s %10s  %s" % ("item", "qty", "mass kg", "spec"))
    for item, qty, spec, _kind, mass in bom_rows:
        print("%-16s %4d %10s  %s" % (item, qty, mass, spec))
    print("%-16s %4s %10s  %s" % ("machined total", "", "%.6f" % machined_mass, "five parts, geometry times density"))

    failures = []

    for a, b, _kind, value, note in mate_rows:
        if abs(value) > CONTACT_TOLERANCE_MM:
            failures.append("mate %s to %s is %.4f mm apart, it must close (%s)" % (a, b, value, note))

    for a, b, _kind, value, note in clearance_rows:
        if value < assembly.MINIMUM_CLEARANCE_MM - CLEARANCE_TOLERANCE_MM:
            failures.append("%s to %s clears only %.3f mm, under %.1f mm (%s)" % (
                a, b, value, assembly.MINIMUM_CLEARANCE_MM, note
            ))

    if not args.check:
        os.makedirs(os.path.dirname(STEP_PATH), exist_ok=True)
        compound = Part.makeCompound([solids[name] for name in PARTS])
        compound.exportStep(STEP_PATH)
        write_csv(
            BOM_PATH,
            ["item", "qty", "spec", "kind", "mass_kg"],
            bom_rows,
        )
        write_csv(
            CLEARANCE_PATH,
            ["a", "b", "kind", "value_mm", "note"],
            [(a, b, kind, "%.4f" % value, note) for a, b, kind, value, note in mate_rows + clearance_rows],
        )
        print()
        print("wrote %s" % os.path.relpath(STEP_PATH, ROOT))
        print("wrote %s" % os.path.relpath(BOM_PATH, ROOT))
        print("wrote %s" % os.path.relpath(CLEARANCE_PATH, ROOT))
        for key in ("moving_inertia_kg_m2", "handle_inertia_measured_kg_m2", "shaft_inertia_kg_m2"):
            short = {"moving_inertia_kg_m2": "moving", "handle_inertia_measured_kg_m2": "handle", "shaft_inertia_kg_m2": "shaft"}[key]
            old = values.get(key, {}).get("value")
            if old is None or relative_error(inertia[short], old) > INERTIA_TOLERANCE:
                print("NOTE %s is %.12f now, params/joint.json has %s" % (key, inertia[short], old))
        for failure in failures:
            print("NOTE %s" % failure)
        return 0

    old_inertia = values.get("moving_inertia_kg_m2", {}).get("value")
    old_handle = values.get("handle_inertia_measured_kg_m2", {}).get("value")
    if old_inertia is None or old_handle is None:
        failures.append("params/joint.json has no measured inertia to compare with")
    else:
        if relative_error(inertia["moving"], old_inertia) > INERTIA_TOLERANCE:
            failures.append("moving inertia %.8f against recorded %.8f" % (inertia["moving"], old_inertia))
        if relative_error(inertia["handle"], old_handle) > INERTIA_TOLERANCE:
            failures.append("handle inertia %.8f against recorded %.8f" % (inertia["handle"], old_handle))

    # Four items are called screw, so the part number of a BOM line is the
    # item and its spec together.
    committed_bom = {(row["item"], row["spec"]): row for row in read_csv(BOM_PATH)}
    if len(committed_bom) != len(bom_rows):
        failures.append(
            "the committed BOM has %d lines and the assembly has %d"
            % (len(committed_bom), len(bom_rows))
        )
    for item, qty, spec, kind, mass in bom_rows:
        key = (item, spec)
        if key not in committed_bom:
            failures.append("%s, %s is not in the committed BOM" % (item, spec))
            continue
        old = committed_bom[key]
        if int(old["qty"]) != qty or old["kind"] != kind:
            failures.append("%s, %s changed in the BOM" % (item, spec))
        if mass and relative_error(float(mass), float(old["mass_kg"])) > 0.001:
            failures.append("%s mass %s against committed %s" % (item, mass, old["mass_kg"]))

    committed_clearance = {(row["a"], row["b"]): row for row in read_csv(CLEARANCE_PATH)}
    for a, b, kind, value, _note in mate_rows + clearance_rows:
        key = (a, b)
        if key not in committed_clearance:
            failures.append("%s to %s is not in the committed table" % (a, b))
            continue
        old = float(committed_clearance[key]["value_mm"])
        if abs(value - old) > (CONTACT_TOLERANCE_MM if kind == "contact" else CLEARANCE_TOLERANCE_MM):
            failures.append("%s to %s is %.4f against committed %.4f" % (a, b, value, old))

    print()
    if failures:
        for failure in failures:
            print("FAIL %s" % failure)
        return 1
    print("PASS %d mates close, %d clearance pairs hold %.1f mm over a full turn, inertia matches"
          % (len(mate_rows), len(clearance_rows), assembly.MINIMUM_CLEARANCE_MM))
    return 0


if INSIDE_FREECAD:
    sys.exit(main())
else:
    sys.exit(reexec_under_freecad())
