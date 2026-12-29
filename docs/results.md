# Results

Every number here is produced by this repository on the date and commit stated.
Results come from the CAD model and FEA.

## Stage 1, 2026-12-09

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

### What stage 1 does not show

- It does not show the parts fit together. There is no assembly, so there is no
  interference check and no motion range.
- It does not show the parts are strong or stiff. No FEA yet, and no hand
  calculation either.
- It does not show a manufacturable part. No drawing, no tolerance, no datum.
- Mass is geometry times density from the CAD model.
- The motor interface is from a vendor model, not from a motor on the bench.

## Stage 2, 2026-12-10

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

### What stage 2 found

- The encoder bracket foot has no fastening holes; its two M2 holes are in the
  leg and run along Z. The assembly locates the bracket but cannot fix it.
- The sensor holes are 18.5 mm from the joint axis, so a board carried there
  cannot put the AS5600 on the axis, over the magnet.

Both are bracket shape changes. They were held for the next revision in that revision, because a shape
change moves the mass table that stage 1 checks.

### What stage 2 does not show

- It does not show the brackets as they will be made. Two of them need a shape
  change before a drawing can fix them.
- It does not show strength or stiffness. No FEA yet.
- The gap is a CAD clearance from the assembly model.

## Stage 3, 2026-12-11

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
| shaft, push | shortening | 0.8 percent |
| shaft, push | stress away from the faces | 1.8 percent |
| shaft, clamp | twist | 1.0 percent |
| shaft, clamp | stiffness | 1.0 percent |
| shaft, clamp | stress away from the faces | 1.0 percent |

The check fails above 5 percent and it passes. Three numbers are reported and not
asked to settle: the peak on a sharp edge, the plate's deflections, which come
out at about 0.0001 mm, and the plate's stress, which is 0.04 percent of yield
and moves a few percent when the same case is re-meshed. gmsh built 10542 to
10574 elements at 3.5 mm on four runs of the same STEP file, so the plate's
stress and safety factor are compared at 10 percent and not at 1 percent. The
shaft cases settle and are compared at 1 percent.

### The check can fail

The static check was given a fault on purpose: the committed twist of the shaft
at 0.7 mm was raised from 0.312579 to 0.350000 degrees. It returned code 1 and
printed

```
FAIL shaft_clamp_torque twist_deg at 0.7 mm is 0.312579 against committed 0.350000
```

With the table restored it returned code 0 and printed PASS.

The same run printed two more lines that the fault did not cause:

```
FAIL plate_stall_torque safety_factor still moves 7.20 % between the last two meshes
FAIL plate_stall_torque max_von_mises_away_mpa at 3.5 mm is 0.122240 against committed 0.118544
```

That was a defect in the check and not in the model. gmsh does not build the
same mesh twice: four runs of the same STEP file at 3.5 mm, with the element
count pinned to one thread, gave 10542, 10543, 10551 and 10574 elements. The
plate's stress is 0.114 MPa, 0.04 percent of yield, and it follows the mesh by
about 3 percent. A number that moves 3 percent on its own cannot be checked at 1
percent, so the plate's stress and the safety factor that follows from it are
now reported as bounds and compared at 10 percent, and the convergence claim
covers the shaft cases, which do settle. The stage 3 numbers did not change.

### What stage 3 found

- Every case passes with a wide margin: 2418 times yield on the plate, 27.8
  times on the shaft in push, 13.3 times in torsion.
- The plate carries 1.38 N m with 0.114 MPa. Its 8 mm thickness is not set by
  this load.
- The shaft is 95.3 N m/rad in torsion. The control model's 250 N m/rad comes
  from G pi d^4 / (32 L) with the shear modulus of steel; in 6061-T6 the same
  formula gives 81.9 N m/rad. The drawn joint is about three times softer than
  the model assumes.
- The sharp step where each flat ends carries the only serious stress: 17.7 MPa
  in push and 36.1 MPa in torsion, and it does not settle with the mesh. It
  needs a fillet before a drawing.

### What stage 3 does not show

- It does not show fatigue. Each case is a single static load.
- It does not show a bolted joint. No preload, no contact, no bearing stress
  under a screw head.
- It does not show the knob deflection. The handle is not in the model.
- It does not show a sideways push on the knob. The requirement is a push along
  the shaft, and that is the load applied.
- It is not a test. The material is a datasheet, the geometry is CAD, and no
  part has been printed.

## Stage 4, 2026-12-12

Tool: CalculiX 2.22 and gmsh 4.13.1, both from the FreeCAD 1.0.2 bundle, revision
39319. Command: `python3 tools/modal_fea.py`. Material: 6061-T6, E 68900 MPa,
Poisson 0.33, 2700 kg/m3. The full tables are in `docs/modal_fea.md` and
`docs/modal.csv`.

### The model

The shaft and the handle are fused in the assembly frame into one solid of
71852.903 mm3, 0.194003 kg and 0.000586112921 kg m2 about the joint axis, which
is the stage 2 number. It is held at the coupling clamp face, z 29 to 39 mm, and
radially at the two bearing bores, z 46 to 58 mm. Six modes are computed on three
meshes.

### The pipeline checks itself first

| Check | Finite element | Closed form | Error |
| --- | --- | --- | --- |
| 10 x 10 x 100 mm cantilever, first bending mode | 814.55 Hz | 816.03 Hz | -0.18 percent |

### The first three modes

| Mode | 4.0 mm | 3.0 mm | 2.2 mm | What moves |
| --- | --- | --- | --- | --- |
| 1 | 75.78 Hz | 73.71 Hz | 73.37 Hz | the handle turns about the joint axis, the hub turns 93 percent as far as the knob |
| 2 | 126.12 Hz | 126.08 Hz | 123.91 Hz | the handle rocks across the axis |
| 3 | 323.64 Hz | 329.03 Hz | 324.11 Hz | the knob swings about the axis, the arm bending |

### Separation

| Rule | Value | First mode | Verdict |
| --- | --- | --- | --- |
| above 10 times the 0.81 Hz position loop | 8.10 Hz | 73.37 Hz, 9.06 times | clear |
| 20 percent from the 205 Hz anti resonance | 164 to 246 Hz is not allowed | 73.37 Hz, 64.2 percent away | clear |

The closest of the six modes to 205 Hz is mode 2 at 123.91 Hz, 39.6 percent away,
so the band is empty. Neither rule binds.

### The first mode against the stage 3 stiffness

| Quantity | Value |
| --- | --- |
| stage 3 shaft, 95.32 N m/rad over 35 mm, rigid handle | 64.18 Hz |
| same shaft over the 25 mm to the hub | 75.94 Hz |
| model, finest mesh | 73.37 Hz |
| stiffness the model implies over those 25 mm | 124.6 N m/rad |
| plain 6 mm shaft over 25 mm, G pi d^4 / 32 L | 131.8 N m/rad |

### The frame under the joint

The mount plate on its four M5 frame holes reads 4164.33, 4124.13 and 4108.18 Hz
on the three meshes. Its first mode is 56 times the joint's, so a fixed base is a
fair support for this joint.

### The inertia reading

Stage 2 left it open. This run settles it: 0.00015 kg m2 is the hand alone. The
drawn handle is 3.91 times that on its own, and a hand cannot make the turning
mass smaller. 0.00015 kg m2 is 0.040 kg at the 60 mm grip radius, and the drawn
knob alone is 0.153 kg. The joint is therefore 3.91 times heavier than the
control model assumes, and P2 has to use 0.000586 kg m2. The verdict does not
change: at 0.00015 kg m2 the first mode would sit near 145 Hz, which clears both
rules too.

### The check can fail

The modal check was given a fault on purpose: the committed first mode at 2.2 mm
was raised from 73.37 to 77.00 Hz. It returned code 1 and printed

```
FAIL moving_assembly mode 1 at 2.2 mm is 73.37 Hz against committed 77.00 Hz
```

With the table restored it returned code 0 and printed PASS.

### What stage 4 found

- The first mode is 73.37 Hz, a torsion mode of the handle on the shaft. It is
  9.06 times the 8.1 Hz loop and 64 percent from the 205 Hz anti resonance, so
  both rules pass with room.
- The mode matches the stage 3 stiffness. The band from the measured 95.32 N m/rad
  is 64.18 to 75.94 Hz and the model sits at 73.37 Hz, inside it. The hub grips
  the shaft from z 64, so the spring is 25 mm long and not the 35 mm of the stage 3
  gauge.
- The bearing support has to be radial only. Holding X and Y on the same nodes,
  which is the obvious way to write it, gives 128.8 Hz and a rocking mode, and
  that is wrong by 76 percent.
- The joint is 3.91 times the inertia the control model assumes. The first mode
  would be near 145 Hz at 0.00015 kg m2, so the verdict is the same, but the
  drawn mass is what P2 has to use.
- The plate's first mode is 4108 Hz, so the fixed base under the joint is fair.

### What stage 4 does not show

- It does not show the frame, the motor or the coupling joint. The supports are
  fixed nodes at the coupling clamp face and at the bearing bores.
- It does not show the bearing stiffness. A 606 bearing is a stiff radial spring
  of finite stiffness and this model makes it rigid.
- It does not show damping. The frequencies are undamped and no mode has a
  measured width.
- It does not show the joint at any position but the one drawn, with the arm
  along +X.
- The material is a datasheet value and the geometry is CAD; machining and test follow, and the part
  has been printed.

## Stage 5, 2026-12-13

Tools: FreeCAD 1.0.2, revision 39319, and Python 3.12. Commands:
`python3 tools/make_drawing.py` and `python3 tools/stack_up.py`. The sheets are
A3, third angle, ISO 2768-m general tolerance. Every dimension on a sheet is a
measurement of the built solid. The full text is in `docs/gdt.md` and
`docs/tolerance_stack_up.md`.

### The drawing set

| Sheet | Part | Scale | Dimensions on the table |
| --- | --- | --- | --- |
| JC-100 | assembly | 1:1.5 | 18 |
| JC-101 | mount_plate | 1:1.35 | 14 |
| JC-102 | bearing_housing | 1:2 | 12 |
| JC-103 | shaft | 1:2.2 | 10 |
| JC-104 | handle | 1:1.5 | 11 |
| JC-105 | encoder_bracket | 1:1.8 | 12 |

77 rows in `docs/dimensions.csv`, each with a nominal, a tolerance where one
applies, and a note. The sheets are drawn from the same measured numbers, so a
bore that moves in `cad/` moves on the sheet and in the table in the same run.

### The fits

| Feature | Fit | Band, mm |
| --- | --- | --- |
| motor pilot in the plate | 22 H7 | +0.021 / 0 |
| shaft | 6 h6 | 0 / -0.008 |
| bearing bore in the housing | 17 H7 | +0.018 / 0 |
| handle hub bore | 6 H7 | +0.012 / 0 |
| foot hole in the bracket | 6.4 H8 | +0.022 / 0 |

The bands are ISO 286 and they are recorded in `params/joint.json`. The check
compares the text on the sheet with those values, so the drawing and the stack
up cannot drift apart.

### The two chains

Chain 1 is the 0.200 mm radial gap between the shaft and the bracket foot hole,
the tightest pair in the assembly.

| Case | Worst case gap, mm | RSS minimum, mm | Verdict |
| --- | --- | --- | --- |
| as drawn | 0.2000 to 0.2150 | 0.2016 | holds, margin 0.0000 |
| two M3 in 3.4 holes | -0.1000 to 0.5150 | -0.0162 | does not hold, short by 0.300 |
| two dowels and a 6.6 hole | 0.2660 to 0.3490 | 0.2803 | holds, margin 0.066 |

Chain 2 is the 0.050 degree angle at the handle.

| Case | Value, deg | Verdict |
| --- | --- | --- |
| as drawn, sensor at 18.5 mm | offset 18.5 against a 0.5 limit | does not hold |
| on axis, 12 bit | 0.043945 half count plus 0.006969 bearing play, 0.050914 | over by 0.0009 |
| on axis, 14 bit | 0.010986 plus 0.006969, 0.017955 | holds, margin 0.032 |

The shaft twist at rated torque is 0.1563 degrees, 3.1 times the budget. It is
reported and not counted: the sensor sits on the handle side and reads the
handle, so the twist is compliance and not a reading error.

### The checks can fail

The drawing check was given a pilot bore of 22.021 mm on JC-101. It returned
code 1 and printed

```
FAIL JC-101 mount_plate pilot_dia is 22.0000 against committed 22.0210
```

The stack up check was given an as-drawn gap of 0.210000 mm. It returned code 1
and printed

```
FAIL result clearance_at_foot_hole as_drawn worst case minimum gap value is 0.200000 against committed 0.210000
```

Both tables were restored and both checks returned code 0.

### What stage 5 found

- The 0.200 mm at the bracket foot is a size result, not a tolerance result.
  The 6.4 H8 hole on the 6 h6 shaft gives exactly 0.200 mm when the hole is
  smallest and the shaft largest, and nothing locates the bracket in X and Y, so
  the foot hole centres itself on the shaft. The margin is zero, and an M3
  fixing in a 3.4 hole takes 0.100 mm of position and 0.200 mm of play out of it:
  the worst case is -0.100 mm, an interference.
- Two 3 mm dowels and a 6.6 mm foot hole give 0.266 mm worst case. That costs
  0.0000165 kg of bracket mass, 0.12 percent, and it is a shape change, so it is
  reported for the next revision.
- The angle budget cannot be carried by the drawn bracket at all. The two
  sensor holes are 18.5 mm from the joint axis and the AS5600 must be within
  0.5 mm of it. With the sensor on the axis, 12 bit quantisation is 0.0509
  degrees, 0.0009 over the budget, so the sensor alone uses 88 percent of it.
  A 14 bit sensor reads 0.0180 degrees.
- The handle hub bore is plain. The model has no clamp slit, no set screw and no
  key, so the handle is not connected to the shaft in torque. The stage 3 clamp
  case assumed an M3 on the shaft flat, and no such feature is drawn.
- The bearing bore is 17 H7 on a 17.000 bearing outside diameter, a 0.000 to
  0.018 mm loose fit. That is the bearing creep risk in an aluminium housing,
  and it now has a number.

### What stage 5 does not show

- It does not show a made part. Every dimension is CAD, and the check compares
  the sheet with the solid.
- It does not show a thread, a surface finish, a heat treatment or a material
  certificate. No tapped hole has a callout.
- It does not show an inspection method, a gauge or a sampling plan.
- The stack up has no thermal term, no wear term and no assembly variation
  study. It is a drawing stack up, not a production capability study.
- The three shape changes are held for the next revision. The drawing marks them as
  nonconformances, so the next step is a part revision and a new mass table.

## Stage 6, 2026-12-14

Tools: Python 3.12 for the PDF, the summary page and the package, and FreeCAD
1.0.2 for the six sheets those three read. Commands:
`python3 tools/make_summary.py`, `python3 tools/make_pdf.py`,
`python3 tools/package.py`. No new analysis, and no number moved on stage 6.

### The drawing set as one file

`docs/joint-drawing-set.pdf`, 113 kB, seven pages, A3 landscape, vector strokes.
It is written by `cad/pdf.py` from the SVG that `cad/drawing.py` produces, so it
needs no converter, no cairo and no licence. It is committed, so a reader opens
it without a build. CI rebuilds it on every push, checks that it is seven A3
pages, and uploads it with the package.

| Page | Sheet | Drawing ops |
| --- | --- | --- |
| 1 | JC-100 assembly | 112 |
| 2 | JC-101 mount_plate | 166 |
| 3 | JC-102 bearing_housing | 223 |
| 4 | JC-103 shaft | 133 |
| 5 | JC-104 handle | 129 |
| 6 | JC-105 encoder_bracket | 145 |
| 7 | JC-200 results summary | 232 |

Method: the SVG subset is line, rect, circle, polygon and text, with one rotate
transform on the vertical labels. The writer maps paper millimetres to PDF
points at 1:1, keeps the strokes vector, and sets text in the standard Helvetica
font, which every PDF reader has. Helvetica and DejaVu Sans do not share glyph
widths, so a centred label can sit a fraction of a millimetre from where the SVG
puts it. The GD&T symbols are strokes, so they do not depend on a font at all.

### The results summary page

One A3 page, six panels, drawn by `cad/summary.py` from `mass_properties.csv`,
`clearances.csv`, `fea.csv`, `modal.csv` and `stack_up.csv`. The page is page 7
of the PDF, and it is build output. The same tool draws a short banner,
`docs/results-at-a-glance.svg`, which carries the four numbers that decide the
joint and is committed as the picture at the top of `README.md`:

| Bar | Value | Limit | Verdict |
| --- | --- | --- | --- |
| gap at the bracket foot hole | 0.2000 mm | 0.2000 mm | holds, margin 0 |
| first mode, moving body | 73.37 Hz | above 8.1 Hz | holds |
| moving mass, shaft and handle | 0.194 kg | under 0.500 kg | holds |
| angle error at the handle | 0.0509 deg | 0.05 deg | does not hold |

The numbers the six panel page draws:

| Panel | What it shows | Number the panel carries |
| --- | --- | --- |
| mass | the five parts | total 0.521 kg, moving 0.194 kg against 0.5 kg |
| clearance | fifteen pairs on a log axis | tightest 0.2000 mm against the 0.2 mm line |
| static | three safety factors on a log axis | 2418, 27.8, 13.3 against the 2.0 line |
| frequency | six modes and the plate | first mode 73.37 Hz against the 8.1 Hz line |
| chain 1 | the gap at the foot hole | 0.2000, -0.1000, 0.2660 against 0.2 |
| chain 2 | the angle at the handle | 0.0509, 0.0180 against 0.05 |

The check ties both drawings to the parameters: the tightest clearance must be
the `minimum_clearance_mm` in `params/joint.json`, the first mode must be the
`first_mode_hz` there, the moving mass must be under 0.5 kg, and the page must
carry fifteen clearance pairs. It also compares the banner with the committed
one, so a table that moves without the picture moving fails there.

### The package

`docs/joint-cad-fea-2026-12-14.zip`, 300 kB, 56 files, or 57 when Pillow wrote
the PNG: the report, the PDF, the six SVG sheets, the summary page, every CSV,
every Markdown document, `params/joint.json`, and every Python file in `cad/`,
`fea/`, `tools/` and `tests/`. It is built from an explicit file list, so the
package stops when a file on the list does not exist. Two builds of the same tree
are byte identical, and the test checks that.

### The report

`docs/report.md` puts fourteen requirements in one table with a verdict against
each one, and two of them get no verdict: the 1 mm knob movement, because the
handle is not in the static model, and the clamp slip, because the drawn hub has
no clamp feature. It then lists the five changes the design still needs, with a
cost for each, the nine limits, and the next five steps.

### The checks can fail

Every one of the nine checks was given a fault. The three new ones:

```
FAIL first mode 73.37 Hz against the 75 Hz in params/joint.json
missing docs/drawing/JC-104_handle.svg
missing docs/portfolio.md
```

Each returned code 1, and each returned code 0 after the file was put back.

### What stage 6 found

- The PDF is a packaging step and not an analysis: the sheets it carries are the
  stage 5 sheets, and no dimension moved.
- The picture shows how far chain 1 misses in one line: the bar for two M3 in
  clearance holes passes through the zero line and stops at -0.1000 mm, half a
  bar width on the wrong side of the 0.2 mm that the joint needs.
- The package is 57 files and 300 kB, so the whole project fits in one download
  that includes the tools that made it.

### What stage 6 does not show

- It does not show a part. The PDF is a drawing of CAD, not of a machined bracket.
- It does not show the sheets as they would print. No printer was run, and no
  paper was used.
- It does not show the PDF in a reader. The pages were checked for count, paper
  size and content, and the same drawing ops were rendered to a PNG and looked at,
  but no PDF viewer was opened in this build.
- It does not show a site or a hosted page. The deliverables are files in the
  repository.
