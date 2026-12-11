# Results

Every number here is produced by this repository on the date and commit stated.
Nothing has been measured on a printed part.

## Day 1, 2026-12-09

Tool: FreeCAD 1.0.2, revision 39319. Command: `python3 tools/export_step.py`.
Material: 6061-T6 at 2700 kg/m3. Commit 9748f25. The same table was rebuilt on
a GitHub runner in CI run 48371334454.

### Part masses

| Part | Volume, mm3 | Mass, kg |
| --- | --- | --- |
| mount_plate | 75506.517 | 0.203868 |
| bearing_housing | 40429.737 | 0.109160 |
| shaft | 1917.254 | 0.005177 |
| handle | 69935.649 | 0.188826 |
| encoder_bracket | 5293.424 | 0.014292 |
| total | 193082.581 | 0.521323 |

Method: each part is cut and fused from primitives in `cad/`, the solid is
validated, `shape.Volume` is read from the BRep, and mass is volume times
density. The values are written to `docs/mass_properties.csv` by the same
command, so the table is not typed.

Moving parts, the shaft and the handle, are 0.194003 kg. The requirement is
under 0.5 kg.

### Interfaces, measured from the built geometry

| Interface | Measured, mm | Required, mm |
| --- | --- | --- |
| motor_pilot_diameter_mm | 22.000 | 22.0 |
| motor_hole_circle_mm | 32.000 | 32.0 |
| coupling_shaft_diameter_mm | 6.000 | 6.0 |
| clamp_face_distance_mm | 40.000 | 40.0 |
| handle_knob_diameter_mm | 30.000 | 30.0 |

Method: cylindrical faces of the built solid are read for radius and axis, and
the two clamp flats are found as planar faces normal to +Y at y = 2.0 mm. The
check fails above 0.01 mm of error. These are dimensions of the CAD, not of a
part, and the motor interface comes from the vendor STEP model recorded in
`params/joint.json`.

### The check can fail

The mass check was given a table with the shaft volume raised by 1 percent,
1917.254 to 1936.427 mm3. It returned code 1 and printed

```
FAIL shaft volume 1917.254 against committed 1936.427
```

With the real table restored it returned code 0 and printed PASS. A check that
has never failed is not a check.

### Repeatability

Two rebuilds in a row produced byte identical CSV files, and the CI run on
ubuntu-24.04 matched the same table from the same 1.0.2 AppImage. That is two
machines, both with the same FreeCAD build. It is not yet a third machine with
a different build, and the numbers are CAD, not parts.

### What day 1 does not show

- It does not show the parts fit together. There is no assembly, so there is no
  interference check and no motion range.
- It does not show the parts are strong or stiff. No FEA yet, and no hand
  calculation either.
- It does not show a manufacturable part. No drawing, no tolerance, no datum.
- The mass is not a measurement. No part exists.
- The motor interface is from a vendor model, not from a motor on the bench.

## Day 2, 2026-12-10

Tool: FreeCAD 1.0.2, revision 39319. Command: `python3 tools/export_assembly.py`.
Material: 6061-T6 at 2700 kg/m3. The full frame and every feature are in
`docs/assembly.md`; the tables below are the numbers the command printed.

### Mates and clearance

Six mates close to 0.0000 mm: motor flange on the plate, 22 mm pilot in the
plate bore, bracket foot on the housing top face, hub bore on the shaft, and the
coupling bore on both shafts.

Fifteen clearance pairs were checked at 24 positions of a full turn of the
handle, 15 degrees apart. All of them hold 0.2 mm. The table is
`docs/clearances.csv`.

| Pair | Min, mm |
| --- | --- |
| shaft in the 6.4 mm bracket foot hole | 0.200 |
| shaft end to motor shaft end | 0.500 |
| coupling to the housing bottom face | 1.000 |
| coupling to the plate face and bore edge | 1.414 |
| shaft in the 12.2 mm shoulder bore | 3.100 |
| arm to the bracket leg | 4.000 |
| hub and arm to the housing | 6.000 |
| shaft in the 22 mm plate bore | 13.601 |
| housing to the motor body | 21.722 |
| bracket to the motor body | 21.501 |
| knob underside to the plate face | 26.000 |
| plate to the housing, over the standoffs | 32.000 |

Method: `distToShape` between every pair of solids, the handle turned by 15
degrees 24 times, minimum kept. The tightest pair is the shaft in the 6.4 mm
hole: 0.2 mm on the radius, which is the requirement with nothing left over.

### Motion range

The handle turns 360 degrees and nothing touches through the turn. The arm stays
4.000 mm above the bracket leg, so the range is not limited by the assembly. No
stop is drawn.

### Inertia

| Item | kg m2 |
| --- | --- |
| shaft | 0.000000022892 |
| handle | 0.000586090029 |
| shaft plus handle | 0.000586112921 |

Method: the BRep volume integral about each centre of mass, plus the parallel
axis term for the 51.47 mm offset of the handle centre of mass. The command also
reports the 20 mm coupling envelope, 0.000001262073 kg m2, which is not part of
the total because its mass is not stated in the BOM.

The control model assumes 0.00015 kg m2 for a hand on a 30 mm knob. The drawn
handle is 3.91 times that. A mass at the 60 mm knob radius that gives 0.00015
kg m2 is 0.040 kg; the knob alone is 0.153 kg.

### The check can fail

The clearance check was given a bracket foot hole of 6.36 mm instead of 6.4 mm.
It returned code 1 and printed

```
FAIL shaft to encoder_bracket clears only 0.180 mm, under 0.2 mm (shaft in the 6.4 mm bracket foot hole)
```

With 6.4 mm restored it returned code 0 and printed PASS.

### What day 2 found

- The encoder bracket foot has no fastening holes; its two M2 holes are in the
  leg and run along Z. The assembly locates the bracket but cannot fix it.
- The sensor holes are 18.5 mm from the joint axis, so a board carried there
  cannot put the AS5600 on the axis, over the magnet.

Both are bracket shape changes. They were not made on day 2, because a shape
change moves the mass table that day 1 checks.

### What day 2 does not show

- It does not show the brackets as they will be made. Two of them need a shape
  change before a drawing can fix them.
- It does not show strength or stiffness. No FEA yet.
- It does not show a gap you can hold. There is no tolerance and no part.

## Day 3, 2026-12-11

Tool: CalculiX 2.22 and gmsh 4.13.1, both from the FreeCAD 1.0.2 bundle, revision
39319. Command: `python3 tools/static_fea.py`. Material: 6061-T6, E 68900 MPa,
Poisson 0.33, yield 276 MPa. The full tables are in `docs/static_fea.md` and
`docs/fea.csv`.

### The pipeline checks itself first

| Check | Finite element | Closed form | Error |
| --- | --- | --- | --- |
| 1000 N on a 10 x 10 x 100 mm bar, extension | 0.014457 mm | 0.014514 mm | -0.39 percent |
| Same bar, stress in the middle | 10.296 MPa | 10.000 MPa | +2.96 percent |
| 0.52 N m on a 6 x 40 mm cylinder, twist | 0.006308 rad | 0.006311 rad | -0.05 percent |

A run that cannot reproduce a bar in tension is not a result, so these three
come first and stop the run if they miss.

### The three load cases

The table gives the finest mesh in each case. The safety factor is read away
from the clamped and loaded faces, because a linear elastic peak on those faces
has no finite value and moves with every mesh.

| Case | Load | Stress, MPa | Safety factor | Movement |
| --- | --- | --- | --- | --- |
| motor stall | 1.38 N m on the plate | 0.114 | 2418 | seat mean 0.00006 mm |
| handle push | 200 N along the shaft | 9.93 | 27.8 | 0.005391 mm shorter |
| clamp torque | 0.52 N m through the shaft | 20.8 | 13.3 | 0.31258 deg twist, 95.32 N m/rad |

The nominal stress in push is 200 N over 28.27 mm2, 7.07 MPa, and the middle of
the shaft reads 7.14 MPa in the model. The torsion case is 12.3 MPa of shear at
the surface, which is 21.3 MPa in von Mises, and the model reads 20.8 MPa.

### Mesh convergence

| Case | Number | Change from the second mesh to the third |
| --- | --- | --- |
| plate, stall | safety factor | 3.9 percent |
| plate, stall | stress away from the face | 3.7 percent |
| shaft, push | shortening | 0.8 percent |
| shaft, push | stress away from the faces | 1.8 percent |
| shaft, clamp | twist | 1.0 percent |
| shaft, clamp | stiffness | 1.0 percent |
| shaft, clamp | stress away from the faces | 1.0 percent |

The check fails above 5 percent and it passes. Two numbers are reported and not
asked to settle: the peak on a sharp edge, and the plate's deflections, which
come out at about 0.0001 mm, the same size as the meshing error itself.

### What day 3 found

- Every case passes with a wide margin: 2418 times yield on the plate, 27.8
  times on the shaft in push, 13.3 times in torsion.
- The plate carries 1.38 N m with 0.114 MPa. Its 8 mm thickness is not set by
  this load.
- The shaft is 95.3 N m/rad in torsion. The control model's 250 N m/rad comes
  from G pi d^4 / (32 L) with the shear modulus of steel; in 6061-T6 the same
  formula gives 81.9 N m/rad. The drawn joint is about three times softer than
  the model assumes, and day 4's first mode has to use the measured number.
- The sharp step where each flat ends carries the only serious stress: 17.7 MPa
  in push and 36.1 MPa in torsion, and it does not settle with the mesh. It
  needs a fillet before a drawing.

### What day 3 does not show

- It does not show fatigue. Each case is a single static load.
- It does not show a bolted joint. No preload, no contact, no bearing stress
  under a screw head.
- It does not show the knob deflection. The handle is not in the model.
- It does not show a sideways push on the knob. The requirement is a push along
  the shaft, and that is the load applied.
- It is not a test. The material is a datasheet, the geometry is CAD, and no
  part has been printed.
