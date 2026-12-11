# joint-cad-fea

The mechanical half of the haptic joint that [tandem-control-model](https://github.com/dwijjoshi14/tandem-control-model)
simulates: a maxon EC-i 40 on one side, a handle on the other, a 6 mm shaft
between them, and five machined parts that hold it together. The parts are
built by a script, so the CAD is a checked artefact and not a screenshot, and
every mass, gap and inertia in this file comes out of that script.

[![build](https://github.com/dwijjoshi14/joint-cad-fea/actions/workflows/build.yml/badge.svg)](https://github.com/dwijjoshi14/joint-cad-fea/actions/workflows/build.yml)

**Status: day 3 of 6.** The five part files are built headless, exported to STEP
and checked against a committed mass table. The assembly puts them in one frame,
checks six mates and fifteen clearances over a full turn of the handle, writes
the BOM, and puts the moving inertia against the number the control model
assumes. Three static load cases are solved with CalculiX on three meshes each,
and the mesh convergence is part of the output. There is no modal run, no
drawing and no print. Nothing here has been measured on a real part.

## Results, as measured

### Parts

Rebuilt from `cad/` by `python3 tools/export_step.py`, 2026-12-09, FreeCAD
1.0.2, density 2700 kg/m3 for 6061-T6:

| Part | Volume, mm3 | Mass, kg |
| --- | --- | --- |
| Mount plate | 75,506.517 | 0.203868 |
| Bearing housing | 40,429.737 | 0.109160 |
| Shaft | 1,917.254 | 0.005177 |
| Handle | 69,935.649 | 0.188826 |
| Encoder bracket | 5,293.424 | 0.014292 |
| **Total** | **193,082.581** | **0.521323** |

The moving parts are the shaft and the handle: 0.194003 kg, under the 0.5 kg in
`docs/requirements.md`. These are geometry times density. Nothing was weighed.

The interface dimensions are measured from the built geometry, not read from
the parameter file:

| Interface | Measured | Required |
| --- | --- | --- |
| Motor pilot diameter | 22.000 mm | 22.0 mm |
| Motor bolt circle | 32.000 mm, 4 holes | 32.0 mm, 4 holes |
| Coupling shaft diameter | 6.000 mm | 6.0 mm |
| Clamp face distance | 40.000 mm | 40.0 mm |
| Handle knob diameter | 30.000 mm | 30.0 mm |

### Assembly

From `python3 tools/export_assembly.py`, 2026-12-10. The frame runs from the
motor flange at z = 0 to the knob top at 114.0 mm, inside the 160 mm envelope.

Six mates close to 0.000 mm. The minimum distance of every pair that does not
touch was checked at 24 positions of a full turn:

| Pair | Min, mm |
| --- | --- |
| Shaft in the 6.4 mm bracket foot hole | **0.200** |
| Shaft end to motor shaft end | 0.500 |
| Coupling to the housing bottom face | 1.000 |
| Shaft in the 12.2 mm shoulder bore | 3.100 |
| Arm to the bracket leg | 4.000 |
| Hub and arm to the housing | 6.000 |
| Shaft in the 22 mm plate bore | 13.601 |
| Plate to the housing, over the 32 mm standoffs | 32.000 |

The handle turns 360 degrees and nothing touches through the turn. The tightest
pair is the shaft in the bracket foot hole: 0.2 mm on the radius, which is the
requirement with nothing left over. The full table is in `docs/assembly.md`.

### Inertia

| Item | kg m2 |
| --- | --- |
| Shaft | 0.000000022892 |
| Handle | 0.000586090029 |
| Shaft plus handle | 0.000586112921 |
| Control model, `hand_inertia_kg_m2` | 0.000150 |

The drawn handle is 3.91 times the inertia the control model assumes. The knob
alone is 0.153 kg at a 60 mm radius; 0.00015 kg m2 is about the inertia of 40 g
at that radius. So either the model's figure is the hand only and the joint adds
3.91 times it, or it is meant to be the whole turning mass and the handle is 3.91
times too heavy. Day 4 picks the reading, because it changes the first mode.

### Static FEA

From `python3 tools/static_fea.py`, 2026-12-11, CalculiX 2.22 and gmsh 4.13.1
from the FreeCAD 1.0.2 bundle, 6061-T6 at 68900 MPa:

| Case | Load | Stress in the body | Safety factor | Movement |
| --- | --- | --- | --- | --- |
| Motor stall | 1.38 N m on the plate | 0.114 MPa | 2418 | seat moves 0.0001 mm |
| Handle push | 200 N along the shaft | 9.93 MPa | 27.8 | 0.0054 mm shorter |
| Clamp torque | 0.52 N m through the shaft | 20.8 MPa | 13.3 | 0.313 deg twist |

Each case runs on three meshes. The change from the second mesh to the third is
under 5 percent on every number the requirement is judged on: 3.9 percent on the
plate safety factor, 1.8 percent on the shaft stress in push, 1.0 percent on the
twist. The peak stress on a sharp edge and the plate's 0.0001 mm deflections are
reported and not asked to settle, because both sit at the size of the meshing
error itself.

The shaft is 95.3 N m/rad in torsion, and the control model's 250 N m/rad comes
from applying G pi d^4 / (32 L) with the shear modulus of steel. In 6061-T6 the
same formula gives 81.9 N m/rad. The drawn joint is softer than the model by
about three times, which day 4 has to carry into the first mode. The full tables,
with the mesh sizes and the closed form checks, are in `docs/static_fea.md`.

## What is here

```
cad/*.py               the five parts, built from primitives
cad/assembly.py        the frame, the mates, the clearance pairs, the BOM
cad/step/*.step        the export, one file per part plus the assembly
fea/mesh.py            gmsh meshing of a STEP part, and the node sets
tools/static_fea.py    three load cases on three meshes, solved with CalculiX
params/joint.json      every number with its source or its ASSUMED mark
docs/requirements.md   envelope, load cases, stiffness, interfaces
docs/assembly.md       the frame, the mate and clearance tables, what it found
docs/static_fea.md     the models, the three cases, the convergence, what it found
docs/bom.csv           the bill of materials, written by the tool
docs/clearances.csv    every mate and every clearance pair, written by the tool
docs/fea.csv           every stress, movement and safety factor, written by the tool
docs/mass_properties.csv  the committed table the build is checked against
tools/export_step.py   rebuild, export, and check the parts, all headless
tools/export_assembly.py  assemble, check the gaps, write the BOM and inertia
tests/                 the claims, executable
```

A reader with no CAD licence can open the STEP files in any free viewer. They
are build output, so they are not committed; the commands above write them. The
part scripts are the source of truth.

## How to run it

FreeCAD 1.0.2, headless. On a machine where `freecadcmd` is not on the path,
point `FREECADCMD` at it:

```
export FREECADCMD=/path/to/freecadcmd
python3 tools/export_step.py            # rebuild, write STEP and the mass table
python3 tools/export_step.py check      # rebuild and compare with the table
python3 tools/export_assembly.py        # assemble, write the BOM and clearances
python3 tools/export_assembly.py check  # assemble and compare every gap
export GMSH=/path/to/gmsh CCX=/path/to/ccx
python3 tools/static_fea.py             # three load cases, three meshes each
python3 tools/static_fea.py check       # same, and compare with the table
python3 -m unittest discover -s tests -v
```

gmsh and CalculiX are inside the FreeCAD 1.0.2 release bundle, in `usr/bin`, so
the FEA needs no separate install and no licence. The run takes about six
minutes on two cores. Meshes and solver files go to `fea/work/`, which is build
output and not committed.

The check modes are the ones that matter. The parts fail if a volume or mass
moves by more than 0.1 percent, or a measured interface is more than 0.01 mm
from the requirement. The assembly fails if a mate stops closing, a clearance
drops under 0.2 mm, or the inertia moves by more than 1 percent.

Both checks were given a fault on purpose and both returned code 1: the shaft
volume raised 1 percent, and the bracket foot hole cut to 6.36 mm, which printed

```
FAIL shaft to encoder_bracket clears only 0.180 mm, under 0.2 mm (shaft in the 6.4 mm bracket foot hole)
```

## How the joint goes together

```
  motor maxon EC-i 40, flange face at z = 0      fixed
  mount plate, 22 H7 pilot, 4 x M2.5 on 32 mm    z 0 to 8
  standoffs, 4 x M4 x 32 mm, on a 40 mm grid     z 8 to 40
  bearing housing, two 606 bearings              z 40 to 58
  encoder bracket, foot on the housing top face  z 40 to 65
  shaft 6 h6, 40 mm between clamp faces          z 19 to 89
  handle, hub on the shaft, 30 mm knob           z 64 to 114
```

The coupling spans z 9 to 39 and clamps the motor shaft and the lower shaft
flat. The full frame, with every mate and every gap, is in `docs/assembly.md`.

## Limits, stated on purpose

- The parts meet now, and the gaps are CAD distances. No tolerance, no print,
  no measurement, so 0.200 mm is a design value and not a gap you can hold.
- The motor and the coupling are reference envelopes at measured and assumed
  sizes. They are not the vendor model, and there is no motor on the bench.
- The assembly found two problems in the encoder bracket: its foot has no
  fastening holes, and its sensor holes are 18.5 mm from the joint axis where
  the magnet has to be. Both are shape changes that move the mass table, so
  they are reported in `docs/assembly.md`, not fixed under it.
- No fillets. They change the mass and the stress, and both are easier to add
  once the shape is fixed.
- Masses and inertia are geometry times density. No part has been printed or
  weighed, and no part has been swung on a pendulum.
- The FEA is linear elastic and static. There is no fatigue, no contact, no
  preload in the bolted joints and no nonlinear material.
- The motor screws are a smoothed torque patch on the seating ring and the frame
  screws are fixed nodes, so the joint stiffness at those screws is not modelled.
- The peak stress on the sharp step where each flat ends does not settle with the
  mesh. No fillet is drawn, so that edge needs one before a drawing.
- FEA on a printed part is not FEA on the real part, and neither exists yet.
- SolidWorks was not used. FreeCAD 1.0.2 built every file here.

## What I would add next

Day 4: modal FEA, the first three modes, and the separation check against the
8.1 Hz loop and the 205 Hz anti resonance. It has to use the 95.3 N m/rad the
shaft measures here, not the 250 N m/rad the control model assumes.
