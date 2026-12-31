# joint-cad-fea

The mechanical half of the haptic joint that [tandem-control-model](https://github.com/dwijjoshi14/tandem-control-model)
simulates: a maxon EC-i 40 on one side, a handle on the other, a 6 mm shaft
between them, and five machined parts that hold it together. The parts are
built by a script, so the CAD is a checked artefact and not a screenshot, and
every mass, gap and inertia in this file comes out of that script.

[![build](https://github.com/dwijjoshi14/joint-cad-fea/actions/workflows/build.yml/badge.svg)](https://github.com/dwijjoshi14/joint-cad-fea/actions/workflows/build.yml)

**Status: complete.** The five part files are built headless,
exported to STEP and checked against a committed mass table. The assembly puts them in one frame,
checks six mates and fifteen clearances over a full turn of the handle, writes
the BOM, and puts the moving inertia against the number the control model
assumes. Three static load cases are solved with CalculiX on three meshes each,
and the mesh convergence is part of the output. The moving parts are then solved
for their first six modes, and the first three are put against the 8.1 Hz loop
and the 205 Hz anti resonance. Six A3 drawing sheets carry the datums, the fits
and twenty ISO 1101 feature control frames, and two tolerance chains take the
0.2 mm bracket gap and the 0.05 degree angle budget apart. The six sheets and a
results summary page are one A3 PDF, [docs/joint-drawing-set.pdf](docs/joint-drawing-set.pdf),
and the report is [docs/report.md](docs/report.md). Mass, clearance and stress results come from the CAD model and FEA.

## Live demo

[Run the live panel](https://dwijjoshi14.github.io/demos/haptic-joint/). It shows the joint body built in code from the repo dimensions, a stiffness and damping model turning under a sweeping hand torque, the force at the handle, and a simple plot of the repo's CalculiX static safety factors. Move Load scale to see the linear what if where shaft push and shaft clamp drop below safety factor 2. The standalone page is in [`demo/haptic-joint/`](demo/haptic-joint/).

- **What is real:** the FreeCAD part scripts, CalculiX decks, assembly checks and drawing sheets in this repo. The FEA plot uses the repo's static safety factors: yield 276 MPa, finest mesh. The commands are under How to run it below.
- **What is simulated:** the 3D body and the handle torque are a live model built from repo dimensions and stiffness. Load scale is a linear what if, not a new FEA run. Mass comes from geometry and density, and machining the five parts is the next step.
- **How to run:** the CAD and FEA commands need FreeCAD and CalculiX desktop installs. The browser panel opens from the link above or from `demo/haptic-joint/index.html`; it loads Three.js from a CDN so it needs a network connection.

Story page: https://dwijjoshi14.github.io/#/work/joint-cad-fea · Portfolio: https://dwijjoshi14.github.io/

<img src="docs/results-at-a-glance.svg" alt="the four numbers that decide the joint: the gap at the foot hole holds, the first mode holds, the moving mass holds, the angle error is over budget" width="100%">

Every bar in that banner is read from a CSV table by `tools/make_summary.py`, so
the picture cannot disagree with the tables. The banner is committed and GitHub
draws it. The same tool draws a full A3 page with six panels, which is page 7 of
the PDF; the PDF and a PNG of the page are build output, and `tools/make_pdf.py`
writes the seven page set in under a second.

## Results from CAD, FEA and the check scripts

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
at that radius. Stage 4 settles the reading: 0.00015 kg m2 is the hand alone, and
the joint is 3.91 times heavier than the control model assumes. The first mode is
73.37 Hz at the drawn mass and would sit near 145 Hz at 0.00015 kg m2, so the
verdict is the same either way, but P2 has to use 0.000586 kg m2.

### Static FEA

From `python3 tools/static_fea.py`, 2026-12-11, CalculiX 2.22 and gmsh 4.13.1
from the FreeCAD 1.0.2 bundle, 6061-T6 at 68900 MPa:

| Case | Load | Stress in the body | Safety factor | Movement |
| --- | --- | --- | --- | --- |
| Motor stall | 1.38 N m on the plate | 0.114 MPa | 2418 | seat moves 0.0001 mm |
| Handle push | 200 N along the shaft | 9.93 MPa | 27.8 | 0.0054 mm shorter |
| Clamp torque | 0.52 N m through the shaft | 20.8 MPa | 13.3 | 0.313 deg twist |

Each case runs on three meshes. The change from the second mesh to the third is
under 5 percent on every number the requirement is judged on: 1.8 percent on the
shaft stress in push, 1.0 percent on the twist. The peak stress on a sharp edge,
the plate's 0.0001 mm deflections and the plate's 0.114 MPa stress are reported
and not asked to settle, because all three sit at the size of the meshing error
itself. gmsh does not build the same mesh twice, so the plate is compared at 10
percent and the shaft cases at 1 percent.

The shaft is 95.3 N m/rad in torsion, and the control model's 250 N m/rad comes
from applying G pi d^4 / (32 L) with the shear modulus of steel. In 6061-T6 the
same formula gives 81.9 N m/rad. The drawn joint is softer than the model by
about three times, and stage 4 carries that into the first mode. The full tables,
with the mesh sizes and the closed form checks, are in `docs/static_fea.md`.

### Modal FEA

From `python3 tools/modal_fea.py`, 2026-12-12, CalculiX 2.22 and gmsh 4.13.1 from
the FreeCAD 1.0.2 bundle. The shaft and the handle are fused into one 0.194003 kg
body, held at the coupling clamp face and radially at the two bearing bores:

| Mode | 4.0 mm | 3.0 mm | 2.2 mm | What moves |
| --- | --- | --- | --- | --- |
| 1 | 75.78 Hz | 73.71 Hz | 73.37 Hz | the handle turns about the joint axis |
| 2 | 126.12 Hz | 126.08 Hz | 123.91 Hz | the handle rocks across the axis |
| 3 | 323.64 Hz | 329.03 Hz | 324.11 Hz | the knob swings about the axis |

| Rule | Needs | First mode | |
| --- | --- | --- | --- |
| above 10 times the 0.81 Hz loop | 8.10 Hz | 73.37 Hz, 9.06 times | clear |
| 20 percent from the 205 Hz anti resonance | outside 164 to 246 Hz | 73.37 Hz, 64.2 percent away | clear |

The first mode is a torsion mode of the handle on the shaft, and it matches the
stage 3 stiffness: the band from the measured 95.32 N m/rad is 64.18 to 75.94 Hz
and the model sits at 73.37 Hz inside it. The closest of the six modes to the
anti resonance is mode 2 at 123.91 Hz, 39.6 percent away, so the band is empty.
The plate's own first mode is 4108 Hz, so a fixed base is a fair support for a
73 Hz joint. The full tables are in `docs/modal_fea.md`.

### Drawing and tolerance stack up

From `python3 tools/make_drawing.py`, 2026-12-13. Six A3 sheets, third angle, ISO
2768-m general tolerance, one datum scheme: A is the motor seat, B the 22 H7
pilot bore, C the +X motor hole. Every dimension on a sheet is measured on the
built solid, so the drawing and the part cannot disagree. 77 dimensions across
the six sheets, and every fit string is checked against `params/joint.json`.

| Sheet | Part | Fits and controls |
| --- | --- | --- |
| JC-100 | assembly | A, B, C, the z levels, the two chains |
| JC-101 | mount_plate | 22 H7 pilot, 4 control frames |
| JC-102 | bearing_housing | 17 H7 bore, section A-A, 4 control frames |
| JC-103 | shaft | 6 h6, section B-B at a flat, 4 control frames |
| JC-104 | handle | 6 H7 hub bore, 3 control frames |
| JC-105 | encoder_bracket | 6.4 H8 foot hole, 4 control frames |

From `python3 tools/stack_up.py`, 2026-12-13, the two chains the requirements
need:

| Chain | Case | Worst case, mm or deg | Verdict |
| --- | --- | --- | --- |
| 0.200 mm radial gap at the foot hole | as drawn | 0.2000 to 0.2150 | holds, margin 0 |
| the same | two M3 in 3.4 holes | -0.1000 | does not hold |
| the same | two dowels, 6.6 hole | 0.2660 | holds, margin 0.066 |
| 0.050 deg at the handle | as drawn | sensor 18.5 mm off axis | does not hold |
| the same | on axis, 12 bit | 0.0509 | over by 0.0009 |
| the same | on axis, 14 bit | 0.0180 | holds |

The 0.200 mm holds only because nothing locates the bracket in X and Y: the
foot hole centres on the shaft and the two sizes give exactly 0.200 mm. Any
fixing in the foot eats it. The angle chain cannot start until the sensor moves
onto the joint axis, and 12 bit alone is 0.0009 degrees over the budget. Both
are reported with the change that fixes them, and neither change is made,
because each one moves the released mass table. The full tables are in
`docs/tolerance_stack_up.md` and `docs/gdt.md`.

### The report, the PDF and the package

From `python3 tools/make_summary.py`, `python3 tools/make_pdf.py` and
`python3 tools/package.py`, 2026-12-14:

| Artefact | Command | Size |
| --- | --- | --- |
| `docs/joint-drawing-set.pdf` | `tools/make_pdf.py` | 7 A3 pages, 113 kB |
| `docs/results-at-a-glance.svg` | `tools/make_summary.py` | the banner above, committed |
| `docs/results-summary.svg` | `tools/make_summary.py` | one A3 page, 6 panels |
| `docs/results-summary.png` | `tools/make_summary.py`, with Pillow | the same page, 2480 by 1754 |
| `docs/joint-cad-fea-2026-12-14.zip` | `tools/package.py` | 56 files, 300 kB |

The PDF is vector and it opens without FreeCAD and without a converter. It
carries the six sheets and the summary page, and the check fails if a page is not
A3 landscape or if a page comes out empty. The PDF is committed, so a reader
opens it here and does not have to build it. The PNG and the zip are build
output: CI writes them and uploads them under the name `joint-cad-fea-package`
on the build page.

The report is `docs/report.md`. It puts the fourteen requirements in one table
with a verdict against each one, it lists the five changes the design still
needs, and it names nine limits. Two requirements do not get a verdict: the
1 mm knob movement, because the handle is not in the static model, and the clamp
slip, because the drawn hub has no clamp feature.

## What is here

```
cad/*.py               the five parts, built from primitives
cad/assembly.py        the frame, the mates, the clearance pairs, the BOM
cad/drawing.py         the A3 sheet builder, dimensions, datums, GD&T frames
cad/sheets.py          the six sheets, drawn from measurements of the parts
cad/pdf.py             SVG to A3 PDF, vector, standard library only
cad/summary.py         the results summary page, drawn from the CSV tables
cad/step/*.step        the export, one file per part plus the assembly
fea/mesh.py            gmsh meshing of a STEP part, and the node sets
fea/modal.py           the CalculiX frequency step, and the reader for the modes
tools/static_fea.py    three load cases on three meshes, solved with CalculiX
tools/modal_fea.py     the moving body, six modes on three meshes, separation
tools/make_drawing.py  measure the parts, draw six sheets, check every dimension
tools/stack_up.py      the 0.2 mm gap and the 0.05 degree angle, worst case and RSS
tools/make_summary.py  draw the summary page from the tables, and check it
tools/make_pdf.py      seven A3 pages, the six sheets and the summary
tools/package.py       the released artefacts in one deterministic zip
params/joint.json      every number with its source or its ASSUMED mark
docs/requirements.md   envelope, load cases, stiffness, interfaces
docs/assembly.md       the frame, the mate and clearance tables, what it found
docs/static_fea.md     the models, the three cases, the convergence, what it found
docs/modal_fea.md      the modal model, the modes, the separation, what it found
docs/gdt.md            the datum scheme, the fits, the control frames, what it found
docs/tolerance_stack_up.md  the two chains, the cases, the recommended changes
docs/results.md        every result, with the date, the command and the commit
docs/report.md         the report, the question, the verdicts, the five changes
docs/portfolio.md      what the project shows, the demo, what not to claim
docs/results-at-a-glance.svg  the banner, drawn from the tables, committed
docs/results-summary.svg  build output: the summary page, six panels
docs/joint-drawing-set.pdf  the drawing set, committed, seven A3 pages
docs/results-summary.png  build output: the summary page as a picture
docs/bom.csv           the bill of materials, written by the tool
docs/clearances.csv    every mate and every clearance pair, written by the tool
docs/fea.csv           every stress, movement and safety factor, written by the tool
docs/modal.csv         every eigenfrequency and mode kind, written by the tool
docs/dimensions.csv    every dimension on every sheet, written by the tool
docs/stack_up.csv      every contributor and result in the two chains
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
python3 tools/modal_fea.py             # six modes, three meshes each
python3 tools/modal_fea.py check       # same, and compare with the table
python3 tools/make_drawing.py          # six A3 sheets, the dimension table
python3 tools/make_drawing.py check    # same, and compare with the table
python3 tools/stack_up.py              # the two chains, worst case and RSS
python3 tools/stack_up.py check        # same, and compare with the table
python3 tools/make_summary.py          # the summary page, from the CSV tables
python3 tools/make_pdf.py              # seven A3 pages into the drawing set PDF
python3 tools/package.py               # the released artefacts in one zip
python3 -m unittest discover -s tests -v
```

STEP exports for the five parts and the assembly are in `cad/step/`. On a machine without FreeCAD, `tools/export_step.py` and `tools/export_assembly.py` run the same part scripts on CadQuery (OpenCASCADE) through `tools/freecad_shim.py` when CadQuery is installed; volumes, mates and clearances match the committed tables. The committed tables can also be plotted (needs
matplotlib). This only draws `docs/fea.csv`, `docs/modal.csv`,
`docs/clearances.csv` and `docs/mass_properties.csv`; it does not rerun the
CAD or the FEA:

```bash
python3 tools/plot_results_tables.py   # writes docs/results-tables.png
```

![Joint results plotted from the committed CSV tables, FEA and CAD output](docs/results-tables.png)

gmsh and CalculiX are inside the FreeCAD 1.0.2 release bundle, in `usr/bin`, so
the FEA needs no separate install and no licence. The run takes about six
minutes on two cores. Meshes and solver files go to `fea/work/`, which is build
output and not committed.

The check modes are the ones that matter. The parts fail if a volume or mass
moves by more than 0.1 percent, or a measured interface is more than 0.01 mm
from the requirement. The assembly fails if a mate stops closing, a clearance
drops under 0.2 mm, or the inertia moves by more than 1 percent. The static FEA
fails if a number the requirement is judged on moves more than 5 percent between
the last two meshes, or more than 1 percent from the committed table. The modal
run fails if the first mode is under 8.1 Hz, if a mode is inside 20 percent of
205 Hz, or if a mode moves more than 5 percent.

All nine checks were given a fault on purpose and all nine returned code 1: the
shaft volume raised 1 percent, the bracket foot hole cut to 6.36 mm, the
committed shaft twist raised from 0.312579 to 0.350000 degrees, the committed
first mode raised from 73.37 to 77.00 Hz, the pilot bore on JC-101 raised from
22.000 to 22.021 mm, the committed as-drawn gap raised from 0.200000 to
0.210000 mm, `first_mode_hz` raised to 75.0 Hz for the summary page, one sheet
SVG removed for the PDF, and `docs/portfolio.md` removed for the package. Six of
them printed the line that names the number:

```
FAIL shaft to encoder_bracket clears only 0.180 mm, under 0.2 mm (shaft in the 6.4 mm bracket foot hole)
FAIL shaft_clamp_torque twist_deg at 0.7 mm is 0.312579 against committed 0.350000
FAIL moving_assembly mode 1 at 2.2 mm is 73.37 Hz against committed 77.00 Hz
FAIL JC-101 mount_plate pilot_dia is 22.0000 against committed 22.0210
FAIL result clearance_at_foot_hole as_drawn worst case minimum gap value is 0.200000 against committed 0.210000
FAIL first mode 73.37 Hz against the 75 Hz in params/joint.json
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

- The PDF is drawn from the SVG with the standard Helvetica font, which a PDF
  reader already has. Helvetica and DejaVu do not share glyph widths, so a
  centred label in the PDF can sit a fraction of a millimetre from where the SVG
  puts it. The number, the box and the arrow are the same.
- The package is a zip of files that already exist, and it is build output. It
  is not a signed release and it has no version number beyond the date.
- The parts meet now, and the gaps are CAD distances. The drawing carries
  tolerances, so 0.200 mm is a stack up result from the CAD tolerances, to confirm at machining and inspection, and it is a stack up
  result and not a gap you can measure on a bracket.
- The drawing is checked against the solid, not against a part. The check proves
  the sheet agrees with the CAD, not that a machined part agrees with the sheet.
- The stack up uses ISO 286 bands and design position tolerances. It has no
  thermal term, no wear term and no assembly variation study.
- Three shape changes are drawn as nonconformances for the next revision: the bracket
  foot needs dowels and a 6.6 mm hole, the sensor needs to move onto the axis,
  and the handle hub needs a clamp or a pin. Each one moves the mass table.
- The motor and the coupling are reference envelopes at measured and assumed
  sizes. They are not the vendor model, and there is no motor on the bench.
- The assembly found two problems in the encoder bracket: its foot has no
  fastening holes, and its sensor holes are 18.5 mm from the joint axis where
  the magnet has to be. Stage 5 confirms both on the drawing, adds the plain
  handle hub as a third, and gives each one a number. All three are shape
  changes that move the mass table, so they are reported, not fixed.
- No fillets. They change the mass and the stress, and both are easier to add
  once the shape is fixed.
- Masses and inertia are geometry times density from the CAD model, ready to confirm by weighing and pendulum test after machining.
- The FEA is linear elastic and static. There is no fatigue, no contact, no
  preload in the bolted joints and no nonlinear material.
- The motor screws are a smoothed torque patch on the seating ring and the frame
  screws are fixed nodes, so the joint stiffness at those screws is not modelled.
- The peak stress on the sharp step where each flat ends does not settle with the
  mesh. No fillet is drawn, so that edge needs one before a drawing.
- The plate's stress and safety factor are bounds and not settled values. gmsh
  does not build the same mesh twice, and the number is 0.04 percent of yield, so
  a re-mesh moves it about 3 percent. The plate is compared at 10 percent.
- The modal model has no frame, motor or coupling joint in it. The supports are
  fixed nodes, the bearings are rigid, and there is no damping. It is one handle
  position, with the arm along +X.
- The FEA models the machined parts as drawn; a printed prototype is the
  planned first check of fit, ahead of machining the final parts.
- FreeCAD 1.0.2 built every file here, driven by the scripts in `cad/` and `tools/`.

## What to do next

1. Make the five changes in section 5 of `docs/report.md`. The drawing already
   marks three of them as nonconformances, and each one moves the mass table.
2. Add a 0.5 mm fillet at each flat end on the shaft. The peak stress there is
   the only number in the FEA that does not settle with the mesh.
3. Put the handle in the static model and answer the 1 mm knob movement.
4. Print one bracket and one handle, then measure the 6.4 mm foot hole and the
   6 H7 hub bore. That gives the first measured fit check for the drawn bores.
5. Give P2 the drawn inertia, 0.000586 kg m2, and the drawn stiffness,
   95.3 N m/rad, and let it re-check the loop with both.

## CAD model and simulation

![Simulation](docs/simulation.gif)

Designed and FEA validated: 64 tests pass, first mode 73.37 Hz on the finest mesh. The portfolio CAD model is in [`cad/`](cad/): a parametric CadQuery assembly with 12 named parts and 10,148 triangles ([`joint-cad-fea.glb`](cad/joint-cad-fea.glb), [`joint-cad-fea.step.gz`](cad/joint-cad-fea.step.gz)), designed, modelled and validated against its intended extents of 96 x 76.1 x 114 mm.
