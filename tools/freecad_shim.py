"""CadQuery backed stand in for the small FreeCAD Part API the part scripts use.

FreeCAD is the primary tool for this repo. When freecadcmd is unavailable but
CadQuery (OpenCASCADE) is installed, install() registers Part and FreeCAD
modules with the same calls the cad/ scripts make: makeBox, makeCylinder,
makeCompound, cut, fuse, copy, rotate, Placement, distToShape, exportStep,
Volume, CenterOfMass, MatrixOfInertia and face surfaces. The geometry kernel
is OpenCASCADE either way, so volumes and STEP output match the FreeCAD run.
"""

import sys
import types

import cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface


class Vector:
    def __init__(self, x=0.0, y=0.0, z=0.0):
        self.x, self.y, self.z = float(x), float(y), float(z)

    def _cq(self):
        return cq.Vector(self.x, self.y, self.z)


class Rotation:
    pass


class Placement:
    def __init__(self, base=None, rotation=None):
        self.Base = base or Vector()


class _Surface:
    def __init__(self, face):
        adaptor = BRepAdaptor_Surface(face.wrapped)
        kind = face.geomType()
        if kind == "CYLINDER":
            cyl = adaptor.Cylinder()
            self.TypeId = "Part::GeomCylinder"
            self.Radius = cyl.Radius()
            loc = cyl.Location()
            self.Center = Vector(loc.X(), loc.Y(), loc.Z())
            direction = cyl.Axis().Direction()
            self.Axis = Vector(direction.X(), direction.Y(), direction.Z())
            self.Position = self.Center
        elif kind == "PLANE":
            plane = adaptor.Plane()
            self.TypeId = "Part::GeomPlane"
            direction = plane.Axis().Direction()
            self.Axis = Vector(direction.X(), direction.Y(), direction.Z())
            loc = plane.Location()
            self.Position = Vector(loc.X(), loc.Y(), loc.Z())
            self.Center = self.Position
        else:
            self.TypeId = "Part::Geom" + kind.title()
            self.Axis = Vector(0, 0, 1)
            centre = face.Center()
            self.Position = Vector(centre.x, centre.y, centre.z)
            self.Center = self.Position


class _Face:
    def __init__(self, face):
        self._face = face
        self.Surface = _Surface(face)
        centre = face.Center()
        self.CenterOfMass = Vector(centre.x, centre.y, centre.z)

    @property
    def BoundBox(self):
        return _BoundBox(self._face)


class _Inertia:
    def __init__(self, shape):
        matrix = cq.Shape.matrixOfInertia(shape)
        self.A33 = matrix[2][2]


class _BoundBox:
    def __init__(self, shape):
        box = shape.BoundingBox()
        self.XMin, self.XMax = box.xmin, box.xmax
        self.YMin, self.YMax = box.ymin, box.ymax
        self.ZMin, self.ZMax = box.zmin, box.zmax
        self.XLength = box.xlen
        self.YLength = box.ylen
        self.ZLength = box.zlen


class Shape:
    """Wrap a CadQuery shape with the FreeCAD attributes the scripts read."""

    def __init__(self, shape):
        self._shape = shape

    @property
    def BoundBox(self):
        return _BoundBox(self._shape)

    @property
    def Volume(self):
        return self._shape.Volume()

    @property
    def CenterOfMass(self):
        centre = self._shape.Center()
        return Vector(centre.x, centre.y, centre.z)

    @property
    def MatrixOfInertia(self):
        return _Inertia(self._shape)

    @property
    def ShapeType(self):
        return "Compound" if isinstance(self._shape, cq.Compound) else "Solid"

    @property
    def Solids(self):
        return [Shape(solid) for solid in self._shape.Solids()]

    @property
    def Faces(self):
        return [_Face(face) for face in self._shape.Faces()]

    @property
    def Placement(self):
        return Placement()

    @Placement.setter
    def Placement(self, placement):
        base = placement.Base
        self._shape = self._shape.located(
            cq.Location(cq.Vector(base.x, base.y, base.z))
        )

    def isValid(self):
        return self._shape.isValid()

    def copy(self):
        return Shape(self._shape)

    def cut(self, other):
        return Shape(self._shape.cut(other._shape))

    def fuse(self, other):
        return Shape(self._shape.fuse(other._shape))

    def removeSplitter(self):
        return Shape(self._shape.clean())

    def rotate(self, base, axis, angle_deg):
        rotated = self._shape.rotate(
            (base.x, base.y, base.z), (base.x + axis.x, base.y + axis.y, base.z + axis.z), angle_deg
        )
        self._shape = rotated

    def distToShape(self, other):
        return (self._shape.distance(other._shape), None, None)

    def exportStep(self, path):
        cq.exporters.export(cq.Workplane(obj=self._shape), path)


def makeBox(length, width, height, base=None):
    base = base or Vector()
    return Shape(cq.Solid.makeBox(length, width, height, base._cq()))


def makeCylinder(radius, height, base=None, direction=None):
    base = base or Vector()
    direction = direction or Vector(0, 0, 1)
    return Shape(cq.Solid.makeCylinder(radius, height, base._cq(), direction._cq()))


def makeCompound(shapes):
    return Shape(cq.Compound.makeCompound([shape._shape for shape in shapes]))


def install():
    """Register Part and FreeCAD modules backed by CadQuery."""
    part = types.ModuleType("Part")
    part.makeBox = makeBox
    part.makeCylinder = makeCylinder
    part.makeCompound = makeCompound
    freecad = types.ModuleType("FreeCAD")
    freecad.Vector = Vector
    freecad.Rotation = Rotation
    freecad.Placement = Placement
    freecad.Version = lambda: (0, 0, 0)
    sys.modules["Part"] = part
    sys.modules["FreeCAD"] = freecad
    return freecad
