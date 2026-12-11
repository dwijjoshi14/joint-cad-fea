"""Volume meshes from the STEP files, made with gmsh.

The mesh is a linear or quadratic tetrahedral mesh over the exact BRep, so the
finite element model is the CAD part and no shape is approximated by a grid.

gmsh is called as a program, not as a Python module, so the code needs no
binding and no shared library beyond the gmsh binary. FreeCAD 1.0.2 ships one.
"""

import os
import subprocess

# gmsh element type to node count, for the tetrahedra this code keeps.
TET_TYPES = {4: 4, 11: 10}


class Mesh:
    """Nodes and tetrahedra, with 1 based ids as gmsh wrote them."""

    def __init__(self, nodes, elements, element_order):
        self.nodes = nodes
        self.elements = elements
        self.element_order = element_order

    @property
    def node_count(self):
        return len(self.nodes)

    @property
    def element_count(self):
        return len(self.elements)

    def compact(self):
        """Number the nodes and elements 1 to N, so the .dat numbers match."""
        node_map = {old: new for new, old in enumerate(sorted(self.nodes), start=1)}
        self.nodes = {node_map[old]: xyz for old, xyz in self.nodes.items()}
        elements = {}
        for new, old in enumerate(sorted(self.elements), start=1):
            elements[new] = [node_map[nid] for nid in self.elements[old]]
        self.elements = elements

    def select(self, test):
        """Node ids where test(x, y, z) is true."""
        return [nid for nid, xyz in self.nodes.items() if test(*xyz)]

    def centre(self, element):
        corners = self.elements[element][:4]
        x = sum(self.nodes[n][0] for n in corners) / 4.0
        y = sum(self.nodes[n][1] for n in corners) / 4.0
        z = sum(self.nodes[n][2] for n in corners) / 4.0
        return (x, y, z)

    def diameter(self):
        xs = [p[0] for p in self.nodes.values()]
        ys = [p[1] for p in self.nodes.values()]
        zs = [p[2] for p in self.nodes.values()]
        return (
            max(xs) - min(xs),
            max(ys) - min(ys),
            max(zs) - min(zs),
        )


def geo_text(step_path, size_mm, element_order=2):
    """A gmsh script that meshes one STEP part at a uniform element size."""
    return "\n".join(
        [
            'SetFactory("OpenCASCADE");',
            'Merge "%s";' % os.path.abspath(step_path),
            "Mesh.MshFileVersion = 2.2;",
            "Mesh.ElementOrder = %d;" % element_order,
            "Mesh.CharacteristicLengthMax = %.6f;" % size_mm,
            "Mesh.CharacteristicLengthMin = %.6f;" % size_mm,
            "Mesh.MeshSizeFromCurvature = 0;",
            "Mesh.MeshSizeExtendFromBoundary = 0;",
            "Mesh.Optimize = 1;",
            "Mesh.HighOrderOptimize = 2;",
            "Mesh 3;",
            "",
        ]
    )


def geo_text_cylinder(radius_mm, length_mm, size_mm, element_order=2):
    """A plain cylinder, for the closed form checks. No STEP file needed."""
    return "\n".join(
        [
            'SetFactory("OpenCASCADE");',
            "Cylinder(1) = {0, 0, 0, 0, 0, %.6f, %.6f};" % (length_mm, radius_mm),
            "Mesh.MshFileVersion = 2.2;",
            "Mesh.ElementOrder = %d;" % element_order,
            "Mesh.CharacteristicLengthMax = %.6f;" % size_mm,
            "Mesh.CharacteristicLengthMin = %.6f;" % size_mm,
            "Mesh.MeshSizeFromCurvature = 0;",
            "Mesh.Optimize = 1;",
            "Mesh.HighOrderOptimize = 2;",
            "Mesh 3;",
            "",
        ]
    )


def geo_text_box(x_mm, y_mm, z_mm, size_mm, element_order=2):
    """A plain box, for the closed form checks. No STEP file needed."""
    return "\n".join(
        [
            'SetFactory("OpenCASCADE");',
            "Box(1) = {0, 0, 0, %.6f, %.6f, %.6f};" % (x_mm, y_mm, z_mm),
            "Mesh.MshFileVersion = 2.2;",
            "Mesh.ElementOrder = %d;" % element_order,
            "Mesh.CharacteristicLengthMax = %.6f;" % size_mm,
            "Mesh.CharacteristicLengthMin = %.6f;" % size_mm,
            "Mesh.MeshSizeFromCurvature = 0;",
            "Mesh.Optimize = 1;",
            "Mesh.HighOrderOptimize = 2;",
            "Mesh 3;",
            "",
        ]
    )


# gmsh 4.13 writes the six mid side nodes of a 10 node tetrahedron as
# e01, e12, e20, e03, e23, e13. Abaqus and CalculiX take them as
# e01, e12, e20, e03, e13, e23, so the last two are swapped. This was measured
# on the mesh, not copied from a manual: a straight sided element puts each mid
# node exactly on the midpoint of its edge, and only this order does.
ABAQUS_EDGES = ((0, 1), (1, 2), (2, 0), (0, 3), (1, 3), (2, 3))


def _to_abaqus_order(mesh):
    for eid, nodes in mesh.elements.items():
        if len(nodes) == 10:
            mesh.elements[eid] = nodes[:8] + [nodes[9], nodes[8]]


def _check_mid_nodes(mesh, sample=200):
    """Fail if the mid side nodes are not on the edges they claim."""
    step = max(1, len(mesh.elements) // sample)
    for index, eid in enumerate(sorted(mesh.elements)):
        if index % step:
            continue
        corners = [mesh.nodes[nid] for nid in mesh.elements[eid][:4]]
        for position, (a, b) in enumerate(ABAQUS_EDGES):
            mid = mesh.nodes[mesh.elements[eid][4 + position]]
            edge = [corners[b][axis] - corners[a][axis] for axis in range(3)]
            length2 = sum(value * value for value in edge)
            t = sum((mid[axis] - corners[a][axis]) * edge[axis] for axis in range(3)) / length2
            foot = [corners[a][axis] + t * edge[axis] for axis in range(3)]
            offset = sum((mid[axis] - foot[axis]) ** 2 for axis in range(3)) ** 0.5
            # A mid node on a curved face is projected onto the solid, so the
            # offset is allowed to grow; only the position along the edge is a
            # reliable sign that the node belongs to it.
            if not 0.25 <= t <= 0.75 or offset > 0.5 * length2 ** 0.5:
                raise SystemExit(
                    "element %d node %d is not on edge %d-%d: t %.3f, offset %.3f mm"
                    % (eid, mesh.elements[eid][4 + position], a, b, t, offset)
                )


def _read_msh(path, element_order):
    nodes = {}
    elements = {}
    section = None
    with open(path, encoding="utf-8") as handle:
        for raw in handle:
            line = raw.strip()
            if line.startswith("$"):
                section = line
                continue
            if not line:
                continue
            if section == "$Nodes":
                parts = line.split()
                # The first line of the section is the count, not a node.
                if len(parts) >= 4:
                    nodes[int(parts[0])] = (float(parts[1]), float(parts[2]), float(parts[3]))
            elif section == "$Elements":
                parts = [int(value) for value in line.split()]
                if len(parts) < 3:
                    continue
                kind = parts[1]
                if kind in TET_TYPES:
                    count = TET_TYPES[kind]
                    # tags sit between the number of tags and the node ids
                    first = 3 + parts[2]
                    elements[parts[0]] = parts[first : first + count]
    mesh = Mesh(nodes, elements, element_order)
    mesh.compact()
    if element_order == 2:
        _to_abaqus_order(mesh)
        _check_mid_nodes(mesh)
    return mesh


def build(workdir, name, geo, size_mm, gmsh_cmd="gmsh", element_order=2):
    """Write the script, run gmsh and read the tet mesh back."""
    os.makedirs(workdir, exist_ok=True)
    geo_path = os.path.join(workdir, "%s.geo" % name)
    msh_path = os.path.join(workdir, "%s.msh" % name)
    if os.path.exists(msh_path):
        os.remove(msh_path)
    with open(geo_path, "w", encoding="utf-8") as handle:
        handle.write(geo)
    result = subprocess.run(
        [gmsh_cmd, "-3", "-v", "1", "-o", msh_path, geo_path],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0 or not os.path.exists(msh_path):
        raise SystemExit("gmsh failed on %s\n%s\n%s" % (name, result.stdout[-2000:], result.stderr[-2000:]))
    mesh = _read_msh(msh_path, element_order)
    if not mesh.elements:
        raise SystemExit("gmsh wrote no tetrahedra for %s" % name)
    return mesh
