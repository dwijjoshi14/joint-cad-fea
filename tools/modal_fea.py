#!/usr/bin/env python3
"""Stage 4: modal finite element analysis on the assembly.

The moving parts are the shaft and the handle, clamped together on the upper
flat and supported by the coupling at one end and the two 606 bearings in the
housing. This run meshes that body in its place in the assembly frame and asks
CalculiX for its first six modes. It then puts the first three against the two
rules in docs/requirements.md:

    first mode above 8.1 Hz, 10 times the 0.81 Hz position loop
    first mode at least 20 percent away from the 205 Hz anti resonance

The measured shaft stiffness from stage 3 is used, not the control model's steel
value, because it changes the first mode by a third.

    python3 tools/modal_fea.py
    python3 tools/modal_fea.py --check

The mesher is gmsh and the solver is CalculiX, both from the FreeCAD 1.0.2
bundle. The STEP file of the fused moving body is written by the same file under
freecadcmd, so the run needs no manual step:

    FREECADCMD=/path/to/freecadcmd GMSH=/path/to/gmsh CCX=/path/to/ccx \\
        python3 tools/modal_fea.py

Units are mm, N and MPa, with mass in tonnes so that 1 N is 1 t mm/s2 and the
eigenfrequencies come out in Hz.
"""

import argparse
import csv
import json
import math
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "fea", "work")
CSV_PATH = os.path.join(ROOT, "docs", "modal.csv")
PARAMS_PATH = os.path.join(ROOT, "params", "joint.json")
STEP_DIR = os.path.join(ROOT, "cad", "step")

GMSH = os.environ.get("GMSH", "gmsh")
CCX = os.environ.get("CCX", "ccx")

sys.path.insert(0, ROOT)
from fea import mesh as mesher  # noqa: E402
from fea import modal, solver  # noqa: E402

try:
    import FreeCAD  # noqa: F401

    INSIDE_FREECAD = True
except ImportError:
    INSIDE_FREECAD = False

# Geometry in the assembly frame, from cad/assembly.py and the part scripts.
# The shaft runs z 19 to 89, the coupling clamps it at z 29 to 39, the bearing
# bores sit at z 46 to 58, and the handle hub grips it from z 64 to 84.
SHAFT_RADIUS_LIMIT = 3.05
CLAMP_Z = (29.0, 39.0)
BEARING_Z = (46.0, 58.0)
HUB_START_Z = 64.0
HUB_LENGTH_MM = 20.0
HUB_RADIUS_MM = 10.0
KNOB_TOP_Z = 113.9

# Gauge of the stage 3 stiffness measurement: clamp face at z 39 to the centre of
# the upper flat at z 74. In this model the hub grips the shaft from z 64, so the
# same shaft is 25 mm long between the clamp and the grip.
DAY3_GAUGE_MM = 35.0
ASSEMBLY_GAUGE_MM = HUB_START_Z - CLAMP_Z[1]

# The four M5 frame holes, from cad/mount_plate.py.
FRAME_HOLES = ((40.0, 40.0), (-40.0, 40.0), (40.0, -40.0), (-40.0, -40.0))
FRAME_HOLE_RADIUS = 2.75

MESH_SIZES = {
    "moving_assembly": (4.0, 3.0, 2.2),
    "frame_plate": (5.0, 3.5, 2.5),
}
MODES = 6
REPORTED_MODES = 3

SEPARATION = 0.20
CONVERGENCE = 0.05
RESULT_TOLERANCE = 0.01
# A re-mesh moves an eigenfrequency in the last digit, so 1 percent is the
# relative tolerance and the floor stops the check from arguing about 0.01 Hz.
RESULT_FLOOR = 0.01

# The first mode has to be inside this fraction of the closed form band, because
# the hub is not perfectly rigid and it lengthens the spring a little.
BRACKET_LOW = 0.95
BRACKET_HIGH = 1.02


def load_params():
    with open(PARAMS_PATH, encoding="utf-8") as handle:
        return json.load(handle)["values"]


def write_moving_step():
    """Fuse the shaft and the handle in the assembly frame and export one STEP.

    Runs under freecadcmd. The fuse must add no volume and lose none: the hub
    bore and the shaft are the same 6 mm, so the two solids only touch, and a
    fuse that reports a different volume would mean the two parts overlap or
    that a face was dropped.
    """
    sys.path.insert(0, os.path.join(ROOT, "cad"))
    import Part
    from FreeCAD import Placement, Rotation, Vector

    import assembly
    import handle
    import shaft

    def placed(shape, z):
        moved = shape.copy()
        moved.Placement = Placement(Vector(0.0, 0.0, z), Rotation())
        return moved

    body = placed(shaft.build(), assembly.SHAFT_Z)
    hand = placed(handle.build(), assembly.HANDLE_Z)
    fused = body.fuse(hand).removeSplitter()
    if not fused.isValid():
        raise SystemExit("the fused moving body is not a valid solid")
    summed = body.Volume + hand.Volume
    if abs(fused.Volume - summed) > 1e-4 * summed:
        raise SystemExit(
            "the fuse changed the volume: %.3f against %.3f mm3" % (fused.Volume, summed)
        )
    inertia = assembly.axis_inertia(fused, 2700.0 / 1e9)
    print(
        "moving body %.3f mm3, %.6f kg, %.12f kg m2 about the joint axis, z %.1f to %.1f"
        % (fused.Volume, fused.Volume * 2700.0 / 1e9, inertia, fused.BoundBox.ZMin, fused.BoundBox.ZMax)
    )
    os.makedirs(WORK, exist_ok=True)
    fused.exportStep(os.path.join(WORK, "moving.step"))


def build_moving_step():
    step = os.path.join(WORK, "moving.step")
    os.makedirs(WORK, exist_ok=True)
    if os.path.exists(step):
        os.remove(step)
    if INSIDE_FREECAD:
        write_moving_step()
        return
    command = [os.environ.get("FREECADCMD", "freecadcmd"), os.path.abspath(__file__), "step"]
    result = subprocess.run(command, capture_output=True, text=True)
    for line in result.stdout.splitlines():
        if line.startswith("moving body"):
            print(line)
    if result.returncode != 0 or not os.path.exists(step):
        raise SystemExit("the STEP of the moving body was not written\n%s\n%s" % (
            result.stdout[-2000:], result.stderr[-2000:]))


def check_pipeline():
    """A cantilever bar with a closed form first mode, run before any case."""
    size = 2.0
    bar = mesher.build(
        WORK, "verify_bar_modal", mesher.geo_text_box(10.0, 10.0, 100.0, size), size, gmsh_cmd=GMSH
    )
    fix = bar.select(lambda _x, _y, z: z <= 0.01)
    inp = os.path.join(WORK, "verify_bar_modal.inp")
    modal.write_inp(inp, bar, [("FIX", fix, 1, 3)], 1, fix)
    modes = modal.run(inp, ccx_cmd=CCX)
    measured = modes[0][0]
    second_moment = 10.0 * 10.0 ** 3 / 12.0
    rho_a = modal.DENSITY_TONNE_MM3 * 100.0
    exact = 1.875104 ** 2 / (2.0 * math.pi) * math.sqrt(
        solver.ELASTIC_MODULUS_MPA * second_moment / (rho_a * 100.0 ** 4)
    )
    print(
        "%-12s %-8s %11.3f Hz  closed form %11.3f Hz  %+6.2f %%"
        % ("verify_bar", "mode 1", measured, exact, 100.0 * (measured - exact) / exact)
    )
    failures = []
    if abs(measured - exact) / exact > 0.02:
        failures.append("bar first mode %.2f Hz against closed form %.2f Hz" % (measured, exact))
    return failures


def on_shaft(x, y, _z):
    return math.hypot(x, y) <= SHAFT_RADIUS_LIMIT


def moving_case(mesh):
    """The moving body on its two supports."""
    clamp = mesh.select(lambda x, y, z: on_shaft(x, y, z) and CLAMP_Z[0] <= z <= CLAMP_Z[1])
    bearing = mesh.select(lambda x, y, z: on_shaft(x, y, z) and BEARING_Z[0] <= z <= BEARING_Z[1])
    knob = mesh.select(lambda _x, _y, z: z >= KNOB_TOP_Z)
    hub = mesh.select(
        lambda x, y, z: abs(math.hypot(x, y) - HUB_RADIUS_MM) <= 0.05
        and HUB_START_Z <= z <= HUB_START_Z + HUB_LENGTH_MM
    )
    shaft_top = mesh.select(
        lambda x, y, z: on_shaft(x, y, z) and HUB_START_Z - 8.0 <= z < HUB_START_Z
    )
    if not clamp or not bearing or not knob or not hub or not shaft_top:
        raise SystemExit("a support, the hub or the knob is not on the mesh")
    fixed = [("CLAMP", clamp, 1, 3), ("BEARING", bearing, 1, 1)]
    # dof 1 in a cylindrical system is radial, so the bearings hold the shaft on
    # its axis and still let it turn and slide.
    transforms = [("BEARING", (0.0, 0.0, 0.0, 0.0, 0.0, 1.0))]
    return fixed, transforms, {"knob": knob, "hub": hub, "shaft": shaft_top}


def plate_case(mesh):
    """The frame plate on its four M5 screws, to show the fixed base is stiff."""

    def in_frame_hole(x, y, _z):
        return any(
            math.hypot(x - cx, y - cy) <= FRAME_HOLE_RADIUS + 0.1 for cx, cy in FRAME_HOLES
        )

    fix = mesh.select(in_frame_hole)
    bore = mesh.select(lambda x, y, _z: abs(math.hypot(x, y) - 11.0) <= 0.05)
    if not fix or not bore:
        raise SystemExit("the frame holes or the pilot bore are not on the mesh")
    return [("FRAME", fix, 1, 3)], [], bore


def kind_of(shape, mesh, sets):
    """Name the mode from the knob motion and from what the hub does.

    A torsion mode turns the whole handle: the knob and the hub both move about
    the joint axis, so the hub turns almost as far as the knob. A mode where the
    knob swings about the axis while the hub stands still is the arm bending,
    and a mode where the knob moves across the axis is the handle rocking.
    """
    share = modal.describe(shape, mesh, sets["knob"])
    knob_angle = modal.twist_angle(shape, mesh, sets["knob"])
    hub_angle = modal.twist_angle(shape, mesh, sets["hub"])
    ratio = hub_angle / knob_angle if knob_angle else 0.0
    if share >= 80.0:
        return ("torsion" if ratio >= 0.5 else "arm swing"), share, 100.0 * ratio
    return "bending", share, 100.0 * ratio


def solve_case(name, mesh, size, modes_wanted):
    fixed, transforms, sets = {
        "moving_assembly": moving_case,
        "frame_plate": plate_case,
    }[name](mesh)
    if isinstance(sets, dict):
        measure = sets["knob"] + sets["hub"] + sets["shaft"]
    else:
        measure = sets
    inp = os.path.join(WORK, "%s_%g.inp" % (name, size))
    modal.write_inp(inp, mesh, fixed, modes_wanted, measure, transforms=transforms)
    return modal.run(inp, ccx_cmd=CCX), sets


def convergence_line(values):
    if len(values) < 2 or values[-2] == 0:
        return ""
    return "%.2f %%" % (100.0 * abs(values[-1] - values[-2]) / abs(values[-2]))


def main():
    sys.stdout.reconfigure(line_buffering=True)

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare with the committed table")
    parser.add_argument("mode", nargs="?", choices=["check", "step"],
                        help="check: compare with the table. step: write the moving STEP, under freecadcmd")
    # freecadcmd hands the script path back in argv, so it is dropped here.
    args = parser.parse_args([item for item in sys.argv[1:] if not item.endswith(".py")])
    if args.mode == "step":
        if not INSIDE_FREECAD:
            raise SystemExit("the step mode must run under freecadcmd")
        write_moving_step()
        return 0
    args.check = args.check or args.mode == "check"

    values = load_params()
    loop_hz = 10.0 * values["position_loop_hz"]["value"]
    anti_hz = values["anti_resonance_hz"]["value"]
    stiffness = values["shaft_torsion_stiffness_nm_per_rad"]["value"]
    inertia = values["moving_inertia_kg_m2"]["value"]

    print("the moving body, built by freecadcmd from the stage 1 part scripts")
    build_moving_step()
    print()
    print("closed form check, so the modal pipeline is tested before it is used")
    failures = check_pipeline()
    print()

    rows = []
    by_case = {}
    kinds = {}
    for name, sizes in MESH_SIZES.items():
        wanted = MODES if name == "moving_assembly" else REPORTED_MODES
        for size in sizes:
            if name == "moving_assembly":
                geo = mesher.geo_text(os.path.join(WORK, "moving.step"), size)
            else:
                geo = mesher.geo_text(os.path.join(STEP_DIR, "mount_plate.step"), size)
            mesh = mesher.build(WORK, "%s_%g" % (name, size), geo, size, gmsh_cmd=GMSH)
            modes, measure = solve_case(name, mesh, size, wanted)
            print("%-16s %4.1f mm  %6d elements %7d nodes" % (
                name, size, mesh.element_count, mesh.node_count))
            for number, (frequency, shape) in enumerate(modes, start=1):
                if name == "moving_assembly":
                    kind, share, hub_share = kind_of(shape, mesh, measure)
                    note = "%-9s %5.1f %% about the axis, hub %5.1f %% of the knob" % (
                        kind, share, hub_share)
                else:
                    kind, share, hub_share = "plate", 0.0, 0.0
                    note = "plate bending"
                rows.append((name, "%.1f" % size, mesh.node_count, mesh.element_count,
                             number, frequency, kind, share, hub_share))
                kinds[(name, number)] = (kind, share, hub_share)
                by_case.setdefault((name, number), []).append(frequency)
                print("  mode %d  %8.2f Hz  %s" % (number, frequency, note))
            print()

    # The torsion mode against the closed form band. Stage 3 measured 95.3 N m/rad
    # over a 35 mm gauge; the hub grips the shaft at z 64, so the same shaft is
    # 25 mm long here and the band runs from the stage 3 number to 35/25 of it.
    low = modal.torsion_frequency_hz(stiffness, inertia)
    high = modal.torsion_frequency_hz(stiffness * DAY3_GAUGE_MM / ASSEMBLY_GAUGE_MM, inertia)
    first = by_case[("moving_assembly", 1)][-1]
    implied = inertia * (2.0 * math.pi * first) ** 2

    print("first mode against the closed form")
    print("  stage 3 shaft, 95.32 N m/rad over %.0f mm, rigid handle: %6.2f Hz" % (DAY3_GAUGE_MM, low))
    print("  same shaft over the %.0f mm to the hub:                  %6.2f Hz" % (ASSEMBLY_GAUGE_MM, high))
    print("  model, finest mesh:                                   %6.2f Hz" % first)
    print("  the model implies %.1f N m/rad over the %.0f mm gauge, and a plain 6 mm shaft"
          % (implied, ASSEMBLY_GAUGE_MM))
    print("  over that length is %.1f N m/rad" % (
        solver.shear_modulus() * math.pi * 6.0 ** 4 / 32.0 * ASSEMBLY_GAUGE_MM ** -1.0 / 1000.0))
    if first < BRACKET_LOW * low:
        failures.append("first mode %.2f Hz is under the stage 3 closed form %.2f Hz" % (first, low))
    if first > BRACKET_HIGH * high:
        failures.append("first mode %.2f Hz is over the closed form %.2f Hz" % (first, high))

    print()
    print("separation, from docs/requirements.md")
    print("  loop %.2f Hz (10 times the %.2f Hz position loop), the first mode must be above it"
          % (loop_hz, values["position_loop_hz"]["value"]))
    print("  anti resonance %.1f Hz, a mode must be %.0f percent away from it" % (anti_hz, 100.0 * SEPARATION))
    print()
    print("%-16s %-4s %10s  %-8s %12s  %s" % ("case", "mode", "Hz", "kind", "from 205 Hz", "verdict"))
    for name in MESH_SIZES:
        for number in range(1, (MODES if name == "moving_assembly" else REPORTED_MODES) + 1):
            frequency = by_case[(name, number)][-1]
            distance = modal.nearest_ratio(frequency, anti_hz)
            kind = kinds[(name, number)][0]
            verdict = []
            if name == "moving_assembly" and number == 1 and frequency <= loop_hz:
                verdict.append("under the loop")
            if distance < SEPARATION:
                verdict.append("inside the 205 Hz band")
            print("%-16s %-4d %10.2f  %-8s %11.1f %%  %s" % (
                name, number, frequency, kind, 100.0 * distance,
                ", ".join(verdict) if verdict else "clear"))
            if verdict:
                failures.append("%s mode %d at %.2f Hz is %s" % (name, number, frequency, ", ".join(verdict)))

    nearest = min(
        (modal.nearest_ratio(by_case[("moving_assembly", number)][-1], anti_hz), number)
        for number in range(1, MODES + 1)
    )
    print()
    print("closest of the %d modes computed to the anti resonance: mode %d, %.1f percent away"
          % (MODES, nearest[1], 100.0 * nearest[0]))
    print("the plate's first mode is %.2f Hz, so a fixed base is a stiff support for a %.2f Hz joint"
          % (by_case[("frame_plate", 1)][-1], first))

    print()
    print("mesh convergence, change from the previous mesh to the next")
    print("%-16s %-4s %10s %10s %10s  %s" % ("case", "mode", "coarse", "medium", "fine", "last change"))
    for (name, number), series in sorted(by_case.items()):
        if number > REPORTED_MODES:
            continue
        padded = list(series[:3]) + [float("nan")] * (3 - len(series[:3]))
        line = convergence_line(series)
        print("%-16s %-4d %10.2f %10.2f %10.2f  %s" % (
            name, number, padded[0], padded[1], padded[2], line))
        if line and float(line.split()[0]) > 100.0 * CONVERGENCE:
            failures.append("%s mode %d still moves %s between the last two meshes" % (name, number, line))

    print()
    if not args.check:
        with open(CSV_PATH, "w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(["case", "mesh_mm", "nodes", "elements", "mode", "frequency_hz",
                             "kind", "knob_percent", "hub_turn_percent"])
            for name, size, nodes, elements, number, frequency, kind, share, hub_share in rows:
                # A hub to knob ratio only means something when the knob turns.
                hub_text = "%.2f" % hub_share if share >= 50.0 else ""
                writer.writerow([name, size, nodes, elements, number, "%.4f" % frequency,
                                 kind, "%.2f" % share, hub_text])
        print("wrote %s" % os.path.relpath(CSV_PATH, ROOT))
        for failure in failures:
            print("NOTE %s" % failure)
        return 0

    with open(CSV_PATH, newline="", encoding="utf-8") as handle:
        committed = {
            (row["case"], row["mesh_mm"], int(row["mode"])): float(row["frequency_hz"])
            for row in csv.DictReader(handle)
        }
    for name, size, _nodes, _elements, number, frequency, _kind, _share, _hub_share in rows:
        # Modes 4 to 6 are in the table as information. They are local to the
        # knob and the arm, they are not a requirement, and the coarse mesh moves
        # them by about a percent, so the check covers the first three.
        if number > REPORTED_MODES:
            continue
        key = (name, size, number)
        if key not in committed:
            failures.append("%s mode %d at %s mm has no committed frequency" % (name, number, size))
            continue
        old = committed[key]
        if abs(frequency - old) > RESULT_TOLERANCE * abs(old) + RESULT_FLOOR:
            failures.append("%s mode %d at %s mm is %.2f Hz against committed %.2f Hz"
                            % (name, number, size, frequency, old))

    print()
    if failures:
        for failure in failures:
            print("FAIL %s" % failure)
        return 1
    print(
        "PASS first mode %.2f Hz, above the %.1f Hz loop; the nearest of the %d modes is %.0f percent "
        "from the %.0f Hz anti resonance; settled inside %.0f percent over three meshes"
        % (first, loop_hz, MODES, 100.0 * nearest[0], anti_hz, 100.0 * CONVERGENCE)
    )
    return 0


# freecadcmd runs the file without setting __name__ to __main__, so the same file
# also starts itself when FreeCAD is loaded. tools/export_assembly.py does the
# same thing for the same reason.
if INSIDE_FREECAD or __name__ == "__main__":
    sys.exit(main())
