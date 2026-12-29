# Drawing, datums and GD&T

Stage 5 turns the geometry into a drawing set: six A3 sheets, a datum scheme per
part, ISO 1101 feature control frames, and a fit on every feature that carries a
tolerance. Every dimension on a sheet is a number measured on the built solid by

```
python3 tools/make_drawing.py
```

on FreeCAD 1.0.2, 2026-12-13. The sheets are written to `docs/drawing/`, which
is build output like the STEP files, and the dimension table is
`docs/dimensions.csv`. Nothing here is hardware, and no dimension has been
inspected on a part.

## The sheets

| Sheet | Part | Scale | Views |
| --- | --- | --- | --- |
| JC-100 | assembly | 1:1.5 | the frame, the z levels, the datum scheme, the two chains |
| JC-101 | mount_plate | 1:1.35 | plan, front |
| JC-102 | bearing_housing | 1:2 | plan, section A-A |
| JC-103 | shaft | 1:2.2 | front, section B-B at the lower flat |
| JC-104 | handle | 1:1.5 | front, end |
| JC-105 | encoder_bracket | 1:1.8 | plan, front |

Each sheet carries a title block, the third angle note, ISO 2768-m as the
general tolerance, and the date. Holes and bores are drawn from the measured
cylindrical faces of the solid, so a bore that changes in `cad/` changes on the
sheet and in the table in the same run. The check fails if a drawn number moves
by more than 0.005 mm from the committed table, or if a fit string disagrees
with `params/joint.json`.

## The datum scheme

Three datums at the assembly level, and each part hangs off them.

| Datum | Feature | What it fixes |
| --- | --- | --- |
| A | motor seating face, the plate bottom face, z = 0 | the axial stack |
| B | 22 H7 pilot bore, the plate | the motor and shaft axis |
| C | the +X motor hole on the 32 bolt circle | rotation about B |

| Part | A | B | C |
| --- | --- | --- | --- |
| mount_plate | bottom face, the motor seat | 22 H7 pilot bore | +X motor hole |
| bearing_housing | bottom face, on the four standoffs | 17 H7 bearing bore | +X +Y M4 hole |
| shaft | 6 h6 surface | lower flat | upper flat |
| handle | 6 H7 hub bore | hub end face | +Y arm side |
| encoder_bracket | foot bottom face | 6.4 H8 foot hole | leg face at x = 17 |

The pilot is the locating feature on the plate, not the four M2.5 screws. That is
the same statement as `docs/requirements.md`, now on a drawing: the pilot
controls the shaft axis, and its 22 H7 fit with the 22.000 motor pilot lets the
motor move by up to 0.021 mm.

## The fits

Every band is ISO 286, with the diameters measured on the solid and the upper
and lower deviations recorded in `params/joint.json`.

| Feature | Fit | Band, mm | What it does |
| --- | --- | --- | --- |
| motor pilot in the plate | 22 H7 | +0.021 / 0 | locates the motor, sets the shaft axis |
| shaft | 6 h6 | 0 / -0.008 | datum A, runs in two 606 bearings |
| bearing bore in the housing | 17 H7 | +0.018 / 0 | two 606 bearings, 12 mm deep |
| handle hub bore | 6 H7 | +0.012 / 0 | on the shaft |
| foot hole in the bracket | 6.4 H8 | +0.022 / 0 | clearance to the shaft, 0.200 mm minimum |

## The feature control frames

| Sheet | Control | Value | Datum | What it protects |
| --- | --- | --- | --- | --- |
| JC-101 | flatness | 0.05 | | the motor seat, so the motor does not rock |
| JC-101 | perpendicularity | Ø0.02 | A | the pilot bore, so the axis is square to the seat |
| JC-101 | position | Ø0.2 | A B C | the four motor holes |
| JC-101 | position | Ø0.3 | A B | the standoff and frame holes |
| JC-101 | parallelism | 0.05 | A | the top face, where the standoffs land |
| JC-102 | perpendicularity | Ø0.02 | A | the bearing bore, so the bearings are square to the standoffs |
| JC-102 | flatness | 0.05 | | the standoff face |
| JC-102 | parallelism | 0.05 | A | the top face, where the bracket foot sits |
| JC-102 | position | Ø0.3 | A B | the four M4 holes |
| JC-103 | cylindricity | 0.008 | | the 6 h6 surface, the bearing and clamp seat |
| JC-103 | total runout | 0.02 | A | the two journal zones |
| JC-103 | parallelism | 0.02 | A | both flats, so the clamp grips square |
| JC-103 | position | 0.05 | A B | the upper flat to the lower one |
| JC-104 | cylindricity | 0.008 | | the hub bore |
| JC-104 | perpendicularity | 0.05 | A | the hub end face |
| JC-104 | position | Ø0.2 | A B C | the arm and the knob axis |
| JC-105 | flatness | 0.05 | | the foot, on the housing top face |
| JC-105 | perpendicularity | Ø0.05 | A | the foot hole |
| JC-105 | perpendicularity | 0.1 | A | the leg face |
| JC-105 | position | Ø0.2 | A B C | the two sensor holes |

These are design choices, not values read from a standard table. Each one is
tighter than the general tolerance it replaces, and each one is there because a
downstream number depends on it: the pilot bore sets the coupling misalignment,
the bearing bore sets the shaft axis, the flats set the clamp, and the bracket
foot hole sets the clearance carried by `docs/tolerance_stack_up.md`.

## What the drawing found

Three things that stage 1 to 4 could not state, because no drawing existed:

1. The bracket foot has no fastening hole and no locating feature. The foot hole
   centres the bracket on the shaft, and nothing else holds it in X and Y. That
   is why the 0.200 mm clearance holds at exactly 0.200 mm and loses 0.100 mm the
   moment the foot is fixed with M3 clearance holes. The fix is two dowels and a
   6.6 mm hole, and it is a shape change, so it is reported for the next revision.
2. The two sensor holes are at x = 18.5 mm, so the AS5600 sits 18.5 mm from the
   joint axis. The angle budget needs the sensor within 0.5 mm of the axis. As
   drawn the bracket cannot read the joint angle, and the 0.05 degree chain is
   not a tolerance problem but a placement problem.
3. The handle hub bore is a plain 6 H7 bore. The model has no clamp slit, no set
   screw and no key, so the handle is not connected to the shaft in torque. The
   stage 3 clamp case assumes an M3 on the shaft flat; the handle sheet shows that
   this feature is not drawn. It needs a clamp or a pin, and that is a shape
   change and a mass change.

All three are marked on JC-105 and JC-104 as nonconformances. A drawing that
hides them would be a nicer picture and a worse document.

## What this is not

- Dimensions come from the CAD model, ready for machining and inspection, and the check
  compares the drawing with the solid, not with a part.
- No surface finish, no heat treatment, no material certificate and no general
  tolerance other than ISO 2768-m. Those need a supplier and a process.
- No thread is drawn. Screw sizes in the BOM are nominal, and no tapped hole has
  a callout.
- No inspection plan and no gauge. The feature control frames say what to hold,
  not how to measure it.
- The sharp step at each shaft flat end still has no fillet. Stage 3 showed it
  carries the highest stress, and the drawing repeats the note rather than
  hiding it under a smaller tolerance.
