"""CalculiX input, run and output, for a linear elastic static step.

Units: mm, N, MPa. A stress in MPa is the same number in N/mm2, so a yield
strength of 276 MPa is written as 276 and the safety factor is a plain ratio.
"""

import os
import subprocess

MATERIAL = "6061-T6"
ELASTIC_MODULUS_MPA = 68900.0
POISSON = 0.33
YIELD_MPA = 276.0


# Abaqus and CalculiX take the four tetrahedral faces in this order, with the
# corners first and then the three mid side nodes. Indices are 0 based into the
# ten node element.
C3D10_FACES = (
    (0, 1, 2, 4, 5, 6),
    (0, 1, 3, 4, 8, 7),
    (1, 2, 3, 5, 9, 8),
    (0, 2, 3, 6, 9, 7),
)


def write_inp(path, mesh, fix_nodes, loads, measure_nodes, elastic=None, face_loads=()):
    """Write an Abaqus style .inp that CalculiX reads.

    loads is a list of (node id, degree of freedom 1 to 3, force in N).
    face_loads is a list of (element id, face number 1 to 4, pressure in MPa).
    measure_nodes is the set the .dat file reports, so the file stays small.
    """
    modulus, poisson = elastic or (ELASTIC_MODULUS_MPA, POISSON)
    order = mesh.element_order
    element_type = "C3D10" if order == 2 else "C3D4"

    index = {}
    lines = ["*HEADING", "joint-cad-fea static step", "*NODE, NSET=NALL"]
    for number, nid in enumerate(sorted(mesh.nodes), start=1):
        index[nid] = number
        x, y, z = mesh.nodes[nid]
        lines.append("%d, %.9g, %.9g, %.9g" % (number, x, y, z))

    element_index = {}
    lines.append("*ELEMENT, TYPE=%s, ELSET=EALL" % element_type)
    for number, eid in enumerate(sorted(mesh.elements), start=1):
        element_index[eid] = number
        nodes = ",".join(str(index[n]) for n in mesh.elements[eid])
        lines.append("%d, %s" % (number, nodes))

    def write_set(name, node_ids):
        numbers = [index[nid] for nid in node_ids if nid in index]
        if not numbers:
            raise SystemExit("node set %s is empty" % name)
        lines.append("*NSET, NSET=%s" % name)
        for start in range(0, len(numbers), 10):
            lines.append(",".join(str(n) for n in numbers[start : start + 10]))

    write_set("FIX", fix_nodes)
    write_set("MEASURE", measure_nodes)

    lines.extend(
        [
            "*MATERIAL, NAME=%s" % MATERIAL.replace("-", "_"),
            "*ELASTIC",
            "%.1f, %.3f" % (modulus, poisson),
            "*SOLID SECTION, ELSET=EALL, MATERIAL=%s" % MATERIAL.replace("-", "_"),
            "*BOUNDARY",
            "FIX, 1, 3, 0.0",
            "*STEP, PERTURBATION",
            "*STATIC",
            "*CLOAD",
        ]
    )
    for nid, dof, force in loads:
        lines.append("%d, %d, %.9g" % (index[nid], dof, force))
    if face_loads:
        lines.append("*DLOAD")
        for element, face, pressure in face_loads:
            lines.append("%d, P%d, %.9g" % (element_index[element], face, pressure))

    lines.extend(
        [
            "*NODE PRINT, NSET=MEASURE",
            "U",
            "*EL PRINT, ELSET=EALL",
            "S",
            "*END STEP",
            "",
        ]
    )
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines))
    return index


def run(inp_path, ccx_cmd="ccx"):
    """Run CalculiX on the .inp and return the path of the .dat it wrote."""
    workdir = os.path.dirname(os.path.abspath(inp_path))
    job = os.path.splitext(os.path.basename(inp_path))[0]
    result = subprocess.run(
        [ccx_cmd, job],
        cwd=workdir,
        capture_output=True,
        text=True,
    )
    dat = os.path.join(workdir, job + ".dat")
    if not os.path.exists(dat):
        raise SystemExit(
            "CalculiX wrote no .dat for %s\n%s\n%s"
            % (job, result.stdout[-3000:], result.stderr[-3000:])
        )
    if "*ERROR" in result.stdout:
        raise SystemExit("CalculiX error on %s\n%s" % (job, result.stdout[-3000:]))
    return dat


def _rows(lines, start):
    """Numeric rows after a header line, until a line that is not one."""
    out = []
    for line in lines[start + 1 :]:
        parts = line.split()
        if not parts:
            continue
        if len(parts) < 3:
            break
        try:
            out.append([float(value) for value in parts])
        except ValueError:
            break
    return out


def read_dat(path):
    """Displacements per node and stresses per integration point."""
    with open(path, encoding="utf-8") as handle:
        lines = handle.readlines()

    displacements = {}
    stresses = []
    for number, line in enumerate(lines):
        lowered = line.lower()
        if lowered.lstrip().startswith("displacements"):
            for row in _rows(lines, number):
                displacements[int(row[0])] = (row[1], row[2], row[3])
        elif lowered.lstrip().startswith("stresses"):
            for row in _rows(lines, number):
                if len(row) >= 8:
                    stresses.append((int(row[0]), row[2:8]))
    if not displacements:
        raise SystemExit("no displacements in %s" % path)
    if not stresses:
        raise SystemExit("no stresses in %s" % path)
    return displacements, stresses


def von_mises(stress):
    """Von Mises stress from (sxx, syy, szz, sxy, sxz, syz)."""
    sxx, syy, szz, sxy, sxz, syz = stress
    return (
        0.5 * ((sxx - syy) ** 2 + (syy - szz) ** 2 + (szz - sxx) ** 2)
        + 3.0 * (sxy ** 2 + sxz ** 2 + syz ** 2)
    ) ** 0.5


def peak_stress(stresses, element_numbers=None):
    """Largest von Mises over the integration points, optionally per element."""
    best = 0.0
    for element, stress in stresses:
        if element_numbers is not None and element not in element_numbers:
            continue
        best = max(best, von_mises(stress))
    return best


def shear_modulus():
    """G from E and Poisson, for the closed form torsion check."""
    return ELASTIC_MODULUS_MPA / (2.0 * (1.0 + POISSON))


def safety_factor(peak_mpa, yield_mpa=YIELD_MPA):
    return yield_mpa / peak_mpa if peak_mpa > 0 else float("inf")
