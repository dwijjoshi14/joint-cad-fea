# joint-cad-fea

The mechanical half of the haptic joint that [tandem-control-model](https://github.com/dwijjoshi14/tandem-control-model)
simulates: a maxon EC-i 40 on one side, a handle on the other, a 6 mm shaft
between them, and five machined parts that hold it together. The parts are
built by a script, so the CAD is a checked artefact and not a screenshot, and
every mass in this file comes out of that script.

[![build](https://github.com/dwijjoshi14/joint-cad-fea/actions/workflows/build.yml/badge.svg)](https://github.com/dwijjoshi14/joint-cad-fea/actions/workflows/build.yml)

**Status: day 1 of 6.** The five part files are built headless by
`tools/export_step.py`, exported to STEP, and checked against a committed mass
table. There is no assembly yet, no FEA, no drawing and no print. Nothing here
has been measured on a real part.

## Results, as measured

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

## What is here

```
cad/*.py               the five parts, built from primitives
cad/step/*.step        the export, one file per part, written by the command
params/joint.json      every number with its source or its ASSUMED mark
docs/requirements.md   envelope, load cases, stiffness, interfaces
docs/mass_properties.csv  the committed table the build is checked against
tools/export_step.py   rebuild, export, and check, all headless
tests/                 the claim, executable
```

A reader with no CAD licence can open the STEP files in any free viewer. They
are build output, so they are not committed; the command above writes them. The
part scripts are the source of truth.

## How to run it

FreeCAD 1.0.2, headless. On a machine where `freecadcmd` is not on the path,
point `FREECADCMD` at it:

```
export FREECADCMD=/path/to/freecadcmd
python3 tools/export_step.py          # rebuild, write STEP and the mass table
python3 tools/export_step.py check    # rebuild and compare with the table
python3 -m unittest discover -s tests -v
```

The check mode is the one that matters. It rebuilds every part and fails if a
volume or mass moves by more than 0.1 percent, or if a measured interface is
more than 0.01 mm from the requirement.

## How the joint goes together

```
  handle (30 mm knob)                     moving
        |
  encoder bracket          sensor over the shaft end
        |
  shaft 6 h6, 40 mm between clamp faces   moving
        |
  bearing housing, two 606 bearings
        |
  mount plate, 22 H7 pilot, 4 x M2.5 on 32 mm
        |
  maxon EC-i 40
```

Day 2 puts these in one assembly and checks the mates and the clearance.

## Limits, stated on purpose

- The parts are built in their own coordinates. They do not meet yet, so there
  is no interference check and no motion range.
- No fillets. They change the mass and the stress, and both are easier to add
  once the shape is fixed.
- The motor is not modelled. Its interface is measured from maxon's STEP model
  and recorded with its source; the vendor file is not committed, because it is
  not ours to redistribute.
- Masses are geometry times density. No part has been printed or weighed.
- FEA on a printed part is not FEA on the real part, and neither exists yet.
- SolidWorks was not used. FreeCAD 1.0.2 built every file here.

## What I would add next

Day 2: one assembly, mates, motion range at both stops, a 0.2 mm clearance
check on every non contact pair, a BOM, and the inertia at the handle compared
with the 0.00015 kg m2 the control model assumed.
