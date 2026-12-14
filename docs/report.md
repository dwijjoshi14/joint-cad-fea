# Report: the mechanical joint of the tandem haptic handle

2026-12-14. Every number here comes from this repository, from a command that
prints it. Nothing was measured on a part that exists.

## 1. The question

The joint has one degree of freedom. A maxon EC-i 40 sits on one side, a handle
with a 30 mm knob on the other, and a 6 mm shaft in 6061-T6 joins them. The
control model in `tandem-control-model` already simulates this joint. The
question here is the mechanical half: does the shape carry the load, does it fit
together, does it hold the tolerances, and where does it fail.

Four things had to hold:

1. The moving mass is under 0.5 kg and the joint is under 160 mm tall.
2. Every load case has a safety factor above 2.
3. The first mode is above 8.1 Hz, ten times the 0.81 Hz position loop, and at
   least 20 percent from the 205 Hz anti resonance.
4. The 0.2 mm radial gap at the encoder bracket foot hole holds as a tolerance,
   and the angle at the handle holds 0.05 degrees.

## 2. The answer, one line per requirement

| Requirement | Target | As drawn | Verdict |
| --- | --- | --- | --- |
| Moving mass | under 0.5 kg | 0.194 kg | holds |
| Overall height | under 160 mm | 114.0 mm | holds |
| Safety factor, worst case | above 2 | 13.3, shaft in clamp torque | holds |
| Pilot face movement, motor stall | under 0.2 mm | 0.00006 mm mean | holds |
| Knob movement, 200 N push | under 1 mm | not modelled, shaft alone 0.0054 mm | not shown |
| First mode | above 8.1 Hz | 73.37 Hz, 9.06 times | holds |
| First mode | 20 percent from 205 Hz | 39.6 percent, band empty | holds |
| Coupling stiffness | 250 N m/rad | 95.32 N m/rad | does not hold, three times softer |
| Clamp slip at 2 times rated torque | 0.52 N m | 2.083 N m capacity, but no clamp feature is drawn | not shown |
| Angle at the handle | under 0.05 deg | 0.0509 deg with a 12 bit sensor on the axis | over by 0.0009 deg |
| Same, 14 bit sensor | under 0.05 deg | 0.0180 deg | holds |
| Gap at the bracket foot hole | 0.200 mm as drawn | 0.2000 mm, margin 0 | holds with nothing to spare |
| Same, foot fixed with two M3 | 0.200 mm | -0.1000 mm | does not hold |
| Same, two dowels and a 6.6 mm hole | 0.200 mm | 0.2660 mm, margin 0.066 | holds |

Two answers are not a pass and not a fail, and the report keeps them apart from
the rest. The knob movement is not shown because the handle is not in the static
model. The clamp slip capacity is a calculation on a feature that the drawing
does not have.

## 3. How the numbers were produced

Six commands, one per day, each one a tool in this repository. Each tool writes
a CSV table and checks the table it wrote. The seventh check is the test suite,
which runs the same commands a reader runs.

| Day | Command | What it writes | What it proves |
| --- | --- | --- | --- |
| 1 | `tools/export_step.py` | STEP files, `docs/mass_properties.csv` | the five solids build, validate, and match a committed mass table |
| 2 | `tools/export_assembly.py` | `docs/bom.csv`, `docs/clearances.csv` | six mates close, fifteen pairs keep 0.2 mm over a full turn |
| 3 | `tools/static_fea.py` | `docs/fea.csv` | three load cases on three meshes, settled inside 5 percent |
| 4 | `tools/modal_fea.py` | `docs/modal.csv` | six modes on three meshes, the loop and the anti resonance |
| 5 | `tools/make_drawing.py`, `tools/stack_up.py` | `docs/dimensions.csv`, `docs/stack_up.csv` | 77 dimensions measured on the solid, the five fits, the two chains |
| 6 | `tools/make_summary.py`, `tools/make_pdf.py`, `tools/package.py` | the summary page, the drawing set PDF, the package | the report, the picture and the tables carry the same numbers |

Tools: FreeCAD 1.0.2 revision 39319 for the geometry, gmsh 4.13.1 for the meshes,
CalculiX 2.22 for the solves, and Python 3.12. gmsh and CalculiX come inside the
FreeCAD release bundle. There is no licence and no paid tool in the chain.
SolidWorks was not used.

The FEA pipeline checks itself against closed form before it reports a case, so a
solver fault cannot pass as a result:

| Check | Finite element | Closed form | Error |
| --- | --- | --- | --- |
| 10 x 10 x 100 mm bar in tension, extension | 0.014457 mm | 0.014514 mm | -0.39 percent |
| Same bar, stress | 10.296 MPa | 10.000 MPa | +2.96 percent |
| 6 x 40 mm cylinder in torsion, twist | 0.006308 rad | 0.006311 rad | -0.05 percent |
| Cantilever, first bending mode | 814.55 Hz | 816.03 Hz | -0.18 percent |

## 4. Results

### 4.1 The five parts

| Part | Volume, mm3 | Mass, kg |
| --- | --- | --- |
| Mount plate, 100 x 100 x 8 | 75,506.517 | 0.203868 |
| Bearing housing, 50 x 50 x 18 | 40,429.737 | 0.109160 |
| Shaft, 6 h6 x 70 | 1,917.254 | 0.005177 |
| Handle, 30 mm knob | 69,935.649 | 0.188826 |
| Encoder bracket | 5,293.424 | 0.014292 |
| Total | 193,082.581 | 0.521323 |

Mass is volume times 2700 kg/m3. The moving parts are the shaft and the handle,
0.194003 kg. Five interface dimensions are read from the built solids and all
five are within 0.001 mm of the requirement, so the motor interface from the
vendor STEP model is in the CAD and not only in a note.

### 4.2 The assembly

Six mates close to 0.0000 mm: motor flange on the plate, 22 mm pilot in the
plate bore, bracket foot on the housing top, hub bore on the shaft, and the
coupling bore on both shafts. Fifteen pairs that do not touch were checked at 24
handle positions, 15 degrees apart. The tightest is the shaft in the 6.4 mm
bracket foot hole at 0.2000 mm. The frame runs from the motor flange at z = 0 to
the knob top at 114.0 mm, inside the 160 mm envelope.

The moving inertia about the joint axis is 0.000586112921 kg m2. The control
model assumes 0.00015 kg m2 for the hand. The drawn handle is 3.91 times that,
and the knob alone is 0.153 kg at a 60 mm radius. The reading day 4 settles is
that 0.00015 kg m2 is the hand and not the handle, so P2 has to use
0.000586 kg m2.

### 4.3 Static strength and stiffness

| Case | Load | Stress away from the loaded faces | Safety factor | Movement |
| --- | --- | --- | --- | --- |
| Motor stall | 1.38 N m on the plate | 0.114 MPa | 2418 | seat moves 0.00006 mm mean |
| Handle push | 200 N along the shaft | 9.93 MPa | 27.8 | 0.0054 mm shorter |
| Clamp torque | 0.52 N m through the shaft | 20.8 MPa | 13.3 | 0.31258 deg, 95.32 N m/rad |

The shaft is 95.32 N m/rad in torsion. The control model uses 250 N m/rad, and
that value comes from G pi d^4 / (32 L) with the shear modulus of steel. In
6061-T6 the same formula gives 81.9 N m/rad. The drawn joint is about three
times softer than the model assumes, and that is a real finding: a 6 mm
aluminium shaft is not a 6 mm steel shaft in torsion.

The sharp step where each flat ends carries 17.7 MPa in push and 36.1 MPa in
torsion. That peak does not settle with the mesh, because the model has no
fillet there. It is reported as a number that needs a fillet, not hidden.

### 4.4 Dynamics

| Mode | 4.0 mm mesh | 3.0 mm mesh | 2.2 mm mesh | What moves |
| --- | --- | --- | --- | --- |
| 1 | 75.78 Hz | 73.71 Hz | 73.37 Hz | the handle turns about the joint axis |
| 2 | 126.12 Hz | 126.08 Hz | 123.91 Hz | the handle rocks across the axis |
| 3 | 323.64 Hz | 329.03 Hz | 324.11 Hz | the knob swings about the axis |

The first mode is 9.06 times the 0.81 Hz loop. The closest mode to the 205 Hz
anti resonance is mode 2 at 123.91 Hz, 39.6 percent away, so the 164 to 246 Hz
band is empty. The first mode matches the day 3 stiffness: the band from the
measured 95.32 N m/rad is 64.18 to 75.94 Hz, and the model sits at 73.37 Hz
inside it. The mount plate on its own has a first mode of 4108 Hz, so a fixed
base is a fair support for a 73 Hz joint.

The bearing support has to be radial only. Holding X and Y on the same nodes,
which is the obvious way to write it, gives 128.8 Hz and a rocking mode, and that
is wrong by 76 percent. The model that ships holds the bores radially.

### 4.5 The drawing set

Six A3 sheets, third angle, ISO 2768-m general tolerance, one datum scheme: A is
the motor seat, B the 22 H7 pilot bore, C the +X motor hole. Each sheet is SVG
written by a tool from measurements of the solid, and the set is converted to one
A3 PDF, `docs/joint-drawing-set.pdf`, with seven pages: six part sheets and a
results summary page.

| Sheet | Part | Scale | Dimensions | Fits and controls |
| --- | --- | --- | --- | --- |
| JC-100 | assembly | 1:1.5 | 18 | datums A, B, C, the z levels, the two chains |
| JC-101 | mount_plate | 1:1.35 | 14 | 22 H7 pilot, 4 control frames |
| JC-102 | bearing_housing | 1:2 | 12 | 17 H7 bore, section A-A, 4 control frames |
| JC-103 | shaft | 1:2.2 | 10 | 6 h6, section B-B at a flat, 4 control frames |
| JC-104 | handle | 1:1.5 | 11 | 6 H7 hub bore, 3 control frames |
| JC-105 | encoder_bracket | 1:1.8 | 12 | 6.4 H8 foot hole, 4 control frames |

77 dimensions are on `docs/dimensions.csv` with a tolerance and a note where one
applies. Twenty feature control frames use six ISO 1101 glyphs. The check fails
if a measured dimension moves, or if a fit string stops matching
`params/joint.json`, so the sheet, the table and the stack up cannot drift apart.

### 4.6 The two tolerance chains

Chain 1 is the 0.200 mm radial gap at the bracket foot hole.

| Case | Worst case gap, mm | RSS minimum, mm | Verdict |
| --- | --- | --- | --- |
| as drawn | 0.2000 to 0.2150 | 0.2016 | holds, margin 0.0000 |
| two M3 in 3.4 holes | -0.1000 to 0.5150 | -0.0162 | does not hold, short by 0.300 |
| two dowels and a 6.6 hole | 0.2660 to 0.3490 | 0.2803 | holds, margin 0.066 |

Chain 2 is the 0.05 degree angle budget at the handle.

| Case | Value, deg | Verdict |
| --- | --- | --- |
| as drawn, sensor at 18.5 mm | 18.5 mm offset against a 0.5 mm limit | does not hold |
| on the axis, 12 bit sensor | 0.043945 half count plus 0.006969 bearing play, 0.050914 | over by 0.0009 |
| on the axis, 14 bit sensor | 0.010986 plus 0.006969, 0.017955 | holds, margin 0.032 |

The shaft twist at rated torque is 0.1563 degrees, 3.13 times the budget. It is
reported and not counted, because the sensor sits on the handle side and reads
the handle. The twist is compliance that the control loop has to damp, not a
reading error.

The 0.200 mm holds only because nothing locates the bracket in X and Y: the hole
centres itself on the shaft and the two sizes give exactly 0.200 mm. Any fixing
in the foot eats the gap. That is the reason the as-drawn margin is zero and not
a comfortable number.

## 5. What does not hold, and what fixes it

Five findings. Each one is a shape change, and each one moves the day 1 mass
table, so none of them is made in this repository. They are reported with a
number, and they are the start of a part revision.

| # | Finding | Number | Fix | Cost |
| --- | --- | --- | --- | --- |
| 1 | The bracket foot has no fastening holes, so nothing fixes it in X and Y | 0.200 mm gap with 0.000 mm margin | two 3 mm dowels, and a 6.6 H8 foot hole | 0.0000165 kg, 0.12 percent of the bracket |
| 2 | The sensor holes sit 18.5 mm from the joint axis, and the AS5600 must be within 0.5 mm of it | 18.5 mm against a 0.5 mm limit | move the sensor onto the axis | a bracket shape change, mass moves |
| 3 | A 12 bit sensor alone uses 88 percent of the angle budget | 0.0509 deg against 0.05 | a 14 bit sensor | 0.0180 deg, margin 0.032 |
| 4 | The handle hub bore is plain. There is no clamp slit, no set screw and no key | the handle carries no torque in the drawing | add a clamp slit and an M3, or a cross pin | a handle shape change, mass moves |
| 5 | The bearing bore is 17 H7 on a 17.000 bearing outside diameter | 0.000 to 0.018 mm loose | a light press fit, or a bearing retaining compound | a tolerance change, no mass change |

Finding 4 matters most, because the day 3 clamp case assumes an M3 on the shaft
flat and that feature does not exist on the drawing. The strength case is
therefore a case about a joint that is not fully drawn. The number stands as a
capacity check on the screw, and it is not a check on the drawn part.

The inertia and the stiffness are two more mismatches with the control model:
3.91 times the assumed inertia and about three times the assumed softness. Both
are reported to P2 as numbers to use, not as defects in the geometry.

## 6. The checks fail on purpose

A check that has never failed is not a check. Every check here was given a fault,
and every one returned code 1:

| Check | Fault given | Line it printed |
| --- | --- | --- |
| mass | shaft volume raised 1 percent | `FAIL shaft volume 1917.254 against committed 1936.427` |
| clearance | bracket foot hole cut to 6.36 mm | `FAIL shaft to encoder_bracket clears only 0.180 mm, under 0.2 mm (shaft in the 6.4 mm bracket foot hole)` |
| static FEA | committed twist raised to 0.350000 deg | `FAIL shaft_clamp_torque twist_deg at 0.7 mm is 0.312579 against committed 0.350000` |
| modal FEA | committed first mode raised to 77.00 Hz | `FAIL moving_assembly mode 1 at 2.2 mm is 73.37 Hz against committed 77.00 Hz` |
| drawing | JC-101 pilot bore raised to 22.021 mm | `FAIL JC-101 mount_plate pilot_dia is 22.0000 against committed 22.0210` |
| stack up | as-drawn gap raised to 0.210000 mm | `FAIL result clearance_at_foot_hole as_drawn worst case minimum gap value is 0.200000 against committed 0.210000` |
| summary sheet | `first_mode_hz` raised to 75.0 Hz in the parameters | `FAIL first mode 73.37 Hz against the 75 Hz in params/joint.json` |
| PDF | one sheet SVG removed | `missing docs/drawing/JC-104_handle.svg`, and the run stops |
| package | `docs/portfolio.md` removed | `missing docs/portfolio.md`, and the run stops |

Every table was restored after its fault, and every check returned code 0.

## 7. Limits: what this report is not

- No part is made. There is no printed bracket, no machined plate, no motor on a
  bench, and no handle in a hand. Every number is CAD and solver output.
- No dimension is inspected. The drawing check proves that a sheet agrees with
  the solid. It does not prove that a machined part agrees with the sheet.
- The knob movement under a sideways push is not shown. The static model has no
  handle, and the push in the requirement is along the shaft.
- The FEA is linear elastic and static. There is no fatigue, no contact, no bolt
  preload and no nonlinear material. The bearing is rigid in the modal model.
- The stack up is a drawing stack up. It has no thermal term, no wear term and no
  assembly variation study, and it uses design position tolerances.
- The drawing has no thread callout, no surface finish, no heat treatment, no
  material certificate and no inspection plan.
- The motor and the coupling are reference envelopes at measured and assumed
  sizes. They are not the vendor model, and the coupling mass is not in the BOM,
  so its inertia is reported and not added.
- The plate's stress and safety factor are bounds. gmsh does not build the same
  mesh twice, and the number is 0.04 percent of yield, so it is compared at 10
  percent and not at 1 percent.
- Three defects and two mismatches are reported and not fixed. The repository
  ends with a design that has five open changes, and that is the honest state of
  a six day CAD and FEA pass on a joint that was not asked to be production
  ready.

## 8. What to do next

In order, and each one is a day of work:

1. Make the five changes in section 5, then rebuild the mass table and the
   drawing. The drawing already marks three of them as nonconformances.
2. Add a 0.5 mm fillet at each flat end and re-run the static cases. The peak
   there is the only number that does not settle with the mesh.
3. Add the handle to the static model and answer the 1 mm knob movement.
4. Print one bracket and one handle, then measure the 6.4 mm foot hole and the
   6 H7 hub bore. A printed part puts the first real measurement in the project.
5. Put the drawn inertia and the drawn stiffness into P2, then re-check the loop
   with 0.000586 kg m2 and 95.3 N m/rad.

## 9. Reproduce it

```
export FREECADCMD=/path/to/freecadcmd
export GMSH=/path/to/gmsh CCX=/path/to/ccx
python3 tools/export_step.py --check
python3 tools/export_assembly.py --check
python3 tools/static_fea.py --check
python3 tools/modal_fea.py --check
python3 tools/make_drawing.py --check
python3 tools/stack_up.py --check
python3 tools/make_summary.py
python3 tools/make_pdf.py --check
python3 tools/package.py --check
python3 -m unittest discover -s tests -v
```

The FEA takes about six minutes on two cores. The rest takes about a minute. The
drawing and the summary need no FreeCAD: the summary reads the CSV tables and the
PDF reads the SVG sheets.

The artefacts to hand someone are:

- [`joint-drawing-set.pdf`](joint-drawing-set.pdf), seven A3 pages: the six
  sheets and the summary. It is committed, so it opens without a build.
  `tools/make_pdf.py` rewrites it in under a second, and CI uploads it with the
  package.
- `docs/results-at-a-glance.svg`, the four numbers that decide the joint on one
  banner. It is committed, so the README shows it without a build.
- `docs/joint-cad-fea-2026-12-14.zip`, written by `tools/package.py`, which holds
  the report, the PDF, the sheets, every table and every script.
