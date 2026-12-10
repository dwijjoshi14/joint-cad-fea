# Assembly

Day 2 puts the five parts in one frame, checks six mates and fifteen clearances,
writes the bill of materials and puts the moving inertia against the number the
control model uses. Every value below comes from

```
python3 tools/export_assembly.py
```

on FreeCAD 1.0.2, 2026-12-10. Nothing here is hardware.

## The frame

The joint axis is Z. z = 0 is the motor flange face, and +Z points from the
motor to the handle.

| Item | z, mm | State |
| --- | --- | --- |
| motor body | -36.0 to 0.0 | reference envelope, from the measured interface |
| mount plate | 0.0 to 8.0 | fixed |
| standoffs, M4 x 32 | 8.0 to 40.0 | hardware, not drawn |
| coupling | 9.0 to 39.0 | reference envelope, turns with the shaft |
| bearing housing | 40.0 to 58.0 | fixed |
| encoder bracket | 40.0 to 65.0 | fixed, foot on the housing top face |
| shaft | 19.0 to 89.0 | moving |
| handle hub | 64.0 to 84.0 | moving |
| knob | 34.0 to 114.0 | moving |

Placements are derived in `cad/assembly.py` from the part scripts and the motor
interface, not typed. The standoff is 32 mm because the coupling must clamp the
lower shaft flat at z = 39.0, and it must stay out of the 12.2 mm shoulder bore
in the housing. That leaves 1.0 mm from the coupling to the plate face and 1.0
mm to the housing face, and it puts the 12 mm bearing zone at shaft local 27 to
39 mm, inside the 20 to 50 mm window between the two clamp faces.

The overall height to the knob top is 114.0 mm, under the 160 mm envelope. The
knob sweeps 45 to 75 mm from the axis, so the outermost point is the 75 mm the
requirements allow. Moving mass is the shaft plus the handle, 0.194003 kg,
under 0.5 kg.

## Mates

A mate is a face contact or a fit. Both must close to 0.000 mm.

| Part | With | mm | Feature |
| --- | --- | --- | --- |
| mount_plate | motor | 0.0000 | motor flange face on the plate bottom face |
| mount_plate | motor | 0.0000 | 22 mm pilot in the 22 H7 plate bore |
| bearing_housing | encoder_bracket | 0.0000 | bracket foot on the housing top face |
| handle | shaft | 0.0000 | handle hub bore 6 on the shaft |
| shaft | coupling | 0.0000 | coupling bore 6 on the shaft, lower clamp face |
| motor | coupling | 0.0000 | coupling bore 6 on the motor shaft |

The bearing housing stands on four M4 standoffs at 40 mm spacing. The two 606
bearings sit in the 17 H7 bore at z 46.0 to 58.0, where the shaft is inside
them. Bearings are not drawn: a fit is zero clearance by definition and the
solid would only add mass that is not ours to claim.

## Clearance, 0.2 mm

Minimum distance for every pair that does not touch, checked at 24 positions of
a full turn of the handle, 15 degrees apart.

| Clear of | With | Min, mm | Why it is on the list |
| --- | --- | --- | --- |
| shaft | mount_plate | 13.601 | shaft through the 22 mm plate bore |
| shaft | bearing_housing | 3.100 | shaft inside the 12.2 mm shoulder bore |
| shaft | encoder_bracket | **0.200** | shaft in the 6.4 mm bracket foot hole |
| shaft | motor | 0.500 | shaft end to motor shaft end |
| coupling | mount_plate | 1.414 | coupling to the plate top face and bore edge |
| coupling | bearing_housing | 1.000 | coupling top face to the housing bottom face |
| coupling | encoder_bracket | 1.000 | coupling to the bracket foot |
| handle | mount_plate | 26.000 | knob underside to the plate top face |
| handle | bearing_housing | 6.000 | arm and hub to the housing |
| handle | encoder_bracket | 4.000 | arm to the bracket leg |
| handle | motor | 42.232 | handle to the motor body |
| mount_plate | bearing_housing | 32.000 | plate top face to the housing bottom face |
| mount_plate | encoder_bracket | 32.000 | plate to the bracket leg |
| bearing_housing | motor | 21.722 | housing to the motor body |
| encoder_bracket | motor | 21.501 | bracket to the motor body |

The tightest pair is the shaft in the 6.4 mm hole in the bracket foot: 0.4 mm on
the diameter, 0.2 mm on the radius. That is the requirement exactly, with no
room to lose. A bracket foot that is turned 0.1 mm off the shaft axis closes
half of it.

The arm passes 4.000 mm above the bracket leg. The leg top is at 65.0 mm and the
arm bottom is at 69.0 mm, so this number does not change with the handle angle.

## Motion range

The handle turns a full 360 degrees and nothing touches through the turn. The
clearance table above is the minimum of 24 positions, so any smaller range is
inside it. No stop feature is drawn, so the joint has no mechanical limit; the
travel limit, if one is needed, is in the drive. `params/joint.json` records 360
degrees as an assumption, not as a requirement from the handoff.

Rotating the shaft with the handle cannot change a distance here, because every
fixed part that meets it is coaxial. Only the handle is turned in the check.

## Bill of materials

`docs/bom.csv` holds the table. Five machined parts, nine hardware lines. Mass
is stated only for the five parts this repository builds:

| Item | Qty | Mass, kg |
| --- | --- | --- |
| mount_plate | 1 | 0.203868 |
| bearing_housing | 1 | 0.109160 |
| shaft | 1 | 0.005177 |
| handle | 1 | 0.188826 |
| encoder_bracket | 1 | 0.014292 |
| machined total | | 0.521323 |

Bearing 606 x 2, M4 x 32 standoff x 4, M4 x 8 screw x 4, M5 x 20 screw x 4,
M2.5 x 8 screw x 4, M2 x 8 screw x 2, rigid clamp coupling, AS5600 module and
magnet, maxon EC-i 40 part 496655.

The hardware masses are not stated because no datasheet was read for them. A
BOM with a guessed screw mass is worse than one with a blank.

## Inertia at the handle

Moment of inertia about the joint axis, from the built geometry at 2700 kg/m3:

| Item | kg m2 |
| --- | --- |
| shaft | 0.000000022892 |
| handle | 0.000586090029 |
| shaft plus handle | 0.000586112921 |
| coupling, envelope only | 0.000001262073 |

The method is the volume integral from the BRep about each centre of mass, plus
the parallel axis term for the 51.47 mm offset of the handle centre of mass.
That offset is the whole story: the knob sits 60 mm from the axis.

The control model assumes `hand_inertia_kg_m2` = 0.00015 for a hand on a 30 mm
knob. The drawn handle alone is 3.91 times that.

| Question | Answer |
| --- | --- |
| Inertia of the drawn handle | 0.000586 kg m2 |
| Assumed in the control model | 0.000150 kg m2 |
| Ratio | 3.91 |
| Mass at 60 mm that gives 0.00015 kg m2 | 0.040 kg |

So the model's number is about the inertia of a 40 g object at the knob radius.
The knob alone is 0.153 kg, a solid 30 x 80 mm aluminium cylinder. Two readings
follow, and they are not the same:

- If 0.00015 is meant to be the hand only, the drawn handle adds 3.91 times it
  and the control model is under the real load by that factor.
- If 0.00015 is meant to be everything the motor turns, the handle is 3.91 times
  too heavy and the knob needs to be a shell of about 40 g at 60 mm.

Day 4 checks the first mode against the moving inertia. Which reading is right
changes that check, so it is reported here and not settled by the CAD.

## What the assembly found

Two things that day 1 could not see, both in the encoder bracket:

1. The foot has no fastening holes. The two M2 holes are in the leg and run
   along Z, so they take a board on top of the leg and cannot fix the foot to
   the housing. The assembly locates the bracket by the shaft and the housing
   top face; it does not fix it.
2. The sensor holes are at x 18.5 mm, 12 mm apart. A board carried there puts
   its centre 18.5 mm from the joint axis, and the AS5600 must sit on that axis,
   over a magnet on the shaft end. As drawn the bracket cannot do that.

Both are shape changes, and a shape change moves the mass table. They are not
made here on day 2, because an assembly that silently re-draws a part is not a
check of the parts. The assembly still holds: the clearance numbers above stand
for the geometry as drawn.

## Limits, stated on purpose

- The motor and the coupling are envelopes at measured and assumed sizes. They
  are not the vendor model and they are not parts in hand.
- No fastener is drawn, so screw lengths are nominal and no thread is checked.
- Clearance is a CAD distance. No tolerance, no print, no measurement.
- The 0.2 mm case is a design value, not a measured gap.
- The inertia is geometry times density, not a pendulum test.
