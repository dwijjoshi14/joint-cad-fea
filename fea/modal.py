"""Modal analysis with CalculiX: the input for a frequency step, and the output.

This is the stage 4 companion to `fea/solver.py`. A static step and a frequency
step share the mesh, the material and the boundary conditions, but the frequency
step needs a density and has no load, so it is written here.

Units are mm, N, MPa, and mass in tonnes. 1 N is 1 t mm/s2, so 2700 kg/m3 is
2.7e-9 t/mm3 and the eigenfrequencies come out in cycles per second, which is Hz.
"""

import os

from fea import solver

DENSITY_KG_M3 = 2700.0
DENSITY_TONNE_MM3 = DENSITY_KG_M3 / 1e12


def write_inp(
    path,
    mesh,
    fixed,
    modes,
    measure_nodes,
    density=DENSITY_TONNE_MM3,
    elastic=None,
    transforms=(),
):
    """Write a frequency step.

    fixed is a list of (set name, node ids, first dof, last dof).
    measure_nodes is the set whose mode shape the .dat file reports.
    transforms is a list of (set name, points) that turn the degrees of freedom
    of that set into a cylindrical system about the Z axis. In that system dof 1
    is radial, 2 is tangential and 3 is axial, so a bearing can hold the shaft
    in X and Y across its bore while it still turns. A plain X and Y boundary on
    the same nodes would also stop the shaft from turning, and that is what this
    option is for.
    """
    modulus, poisson = elastic or (solver.ELASTIC_MODULUS_MPA, solver.POISSON)
    element_type = "C3D10" if mesh.element_order == 2 else "C3D4"

    index = {}
    lines = ["*HEADING", "joint-cad-fea frequency step", "*NODE, NSET=NALL"]
    for number, nid in enumerate(sorted(mesh.nodes), start=1):
        index[nid] = number
        x, y, z = mesh.nodes[nid]
        lines.append("%d, %.9g, %.9g, %.9g" % (number, x, y, z))

    lines.append("*ELEMENT, TYPE=%s, ELSET=EALL" % element_type)
    for number, eid in enumerate(sorted(mesh.elements), start=1):
        nodes = ",".join(str(index[n]) for n in mesh.elements[eid])
        lines.append("%d, %s" % (number, nodes))

    def write_set(name, node_ids):
        numbers = [index[nid] for nid in node_ids if nid in index]
        if not numbers:
            raise SystemExit("node set %s is empty" % name)
        lines.append("*NSET, NSET=%s" % name)
        for start in range(0, len(numbers), 10):
            lines.append(",".join(str(n) for n in numbers[start : start + 10]))

    for name, node_ids, _first, _last in fixed:
        write_set(name, node_ids)
    write_set("MEASURE", measure_nodes)

    material = solver.MATERIAL.replace("-", "_")
    lines.extend(
        [
            "*MATERIAL, NAME=%s" % material,
            "*ELASTIC",
            "%.1f, %.3f" % (modulus, poisson),
            "*DENSITY",
            "%.6g" % density,
            "*SOLID SECTION, ELSET=EALL, MATERIAL=%s" % material,
            "*BOUNDARY",
        ]
    )
    for name, _nodes, first, last in fixed:
        lines.append("%s, %d, %d, 0.0" % (name, first, last))
    for name, points in transforms:
        lines.append("*TRANSFORM, NSET=%s, TYPE=C" % name)
        lines.append(", ".join("%.9g" % value for value in points))
    lines.extend(
        [
            "*STEP, PERTURBATION",
            "*FREQUENCY, STORAGE=YES",
            "%d" % modes,
            "*NODE PRINT, NSET=MEASURE",
            "U",
            "*END STEP",
            "",
        ]
    )
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines))
    return index


def read_modes(path):
    """Eigenfrequencies in Hz and the mode shape on the printed node set.

    The .dat file lists the eigenvalues in one table and the mode shapes in one
    block per mode. CalculiX writes the same time label at the head of every
    block, so the block is found by its node numbers instead: a block starts at
    a low node number and a page break inside it repeats the header at the node
    numbers that follow.
    """
    with open(path, encoding="utf-8") as handle:
        lines = handle.readlines()

    frequencies = []
    in_table = False
    for line in lines:
        upper = line.upper()
        if "EIGENVALUE" in upper:
            in_table = True
            continue
        if not in_table:
            continue
        parts = line.split()
        if len(parts) < 4:
            continue
        try:
            number = int(parts[0])
            values = [float(value) for value in parts[1:]]
        except ValueError:
            continue
        # mode, eigenvalue, rad/time, cycles/time, then the imaginary part
        if len(values) < 3:
            continue
        frequencies.append((number, values[2]))

    blocks = []
    current = None
    last_node = 0
    for index, line in enumerate(lines):
        if not line.lstrip().lower().startswith("displacements"):
            continue
        rows = solver._rows(lines, index)
        if not rows:
            continue
        if current is None or int(rows[0][0]) <= last_node:
            current = {}
            blocks.append(current)
            last_node = 0
        for row in rows:
            current[int(row[0])] = (row[1], row[2], row[3])
            last_node = max(last_node, int(row[0]))

    modes = []
    for position, shape in enumerate(blocks):
        frequency = frequencies[position][1] if position < len(frequencies) else float("nan")
        modes.append((frequency, shape))
    return modes


def run(inp_path, ccx_cmd="ccx"):
    """Solve and return the eigenfrequencies and the mode shapes."""
    dat = solver.run(inp_path, ccx_cmd=ccx_cmd)
    modes = read_modes(dat)
    if not modes:
        raise SystemExit("no eigenfrequencies in %s" % dat)
    return modes


def nearest_ratio(frequency_hz, target_hz):
    """How far a mode is from a target, as a fraction of the target."""
    return abs(frequency_hz - target_hz) / target_hz


def torsion_frequency_hz(stiffness_nm_per_rad, inertia_kg_m2):
    """First torsion mode from a measured stiffness and a rigid handle."""
    return (stiffness_nm_per_rad / inertia_kg_m2) ** 0.5 / (2.0 * 3.141592653589793)


def twist_angle(shape, mesh, node_ids):
    """Mean turn about the joint axis over a node set, in radians per unit.

    The eigenvector is mass normalised, so the size of this angle is arbitrary
    and only the ratio between two sets means anything.
    """
    total = 0.0
    count = 0
    for nid in node_ids:
        x, y, _z = mesh.nodes[nid]
        radius = (x * x + y * y) ** 0.5
        if radius < 0.5:
            continue
        ux, uy, _uz = shape[nid] if nid in shape else (0.0, 0.0, 0.0)
        total += (-ux * y + uy * x) / (radius * radius)
        count += 1
    return total / count if count else 0.0


def describe(shape, mesh, node_ids):
    """Split a mode shape into motion about the joint axis and the rest.

    The knob sits at x = 60 mm, so in a torsion mode it moves almost straight
    along Y with a small radial part. The ratio of the two is what names the
    mode, and it does not depend on how CalculiX scaled the eigenvector.
    """
    tangential = 0.0
    other = 0.0
    for nid in node_ids:
        x, y, _z = mesh.nodes[nid]
        radius = (x * x + y * y) ** 0.5
        if radius == 0.0:
            continue
        ux, uy, uz = shape[nid] if nid in shape else (0.0, 0.0, 0.0)
        t = (-ux * y + uy * x) / radius
        tangential += t * t
        other += ux * ux + uy * uy + uz * uz - t * t
    total = tangential + other
    return 100.0 * tangential / total if total > 0 else 0.0
