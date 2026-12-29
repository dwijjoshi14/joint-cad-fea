# Tolerance stack up

Stage 5 turns the requirements into numbers a drawing can carry. This file takes
two of them through a stack up: the 0.2 mm radial gap between the shaft and the
hole in the encoder bracket foot, and the 0.05 degree angle budget at the
handle.

Date 2026-12-13. Command:

```
python3 tools/stack_up.py
```

`docs/stack_up.csv` holds every contributor and every result. The command
rewrites that file, and `--check` compares a new run with it. Tolerances come from the CAD model, so
every number here is a drawing number and not a measurement.

## The two chains

| Chain | Requirement | Source |
| --- | --- | --- |
| `clearance_at_foot_hole` | 0.200 mm minimum, radial | `docs/assembly.md`, the tightest pair in the assembly |
| `angle_at_handle` | 0.050 degrees | `docs/requirements.md`, the encoder noise budget |

## Method

- The gap is `gap_r = (d_hole - d_shaft) / 2 - offset`. The offset is the
  distance between the hole axis and the shaft axis.
- The worst case puts every contributor at the end that hurts. A tolerance band
  of `t` on a dimension with sensitivity `s` moves the gap by `s * t`.
- The RSS takes the root sum square of the half bands. It gives the middle of
  the distribution and a likely range.
- A clearance has a hard floor, so the worst case governs. The RSS is a hint.
  It is never the reason a gap is called safe.
- The bands are ISO 286 and they live in `params/joint.json`. The 6 mm shaft is
  h6, 0 to -0.008 mm. The 6.4 mm foot hole is H8, 0 to +0.022 mm. The tool reads
  those values and does not type them again.
- Position tolerances, screw play and dowel sizes are design choices. They are
  constants at the top of `tools/stack_up.py`, each with a comment, the way
  `STANDOFF_LENGTH_MM` sits in `cad/assembly.py`.
- All values are in mm. The angle chain is in degrees and the bearing play is
  converted with `atan(play / lever)`.

## Chain 1, the clearance at the foot hole

### As drawn

The foot has no fastening holes, so the hole centres on the shaft and the offset
is zero. Only the two sizes move the gap.

| Contributor | Nominal, mm | Band, mm | Sensitivity |
| --- | --- | --- | --- |
| shaft diameter, 6 h6 | 6.000 | -0.008 to 0.000 | -0.5 |
| foot hole, 6.4 H8 | 6.400 | 0.000 to +0.022 | +0.5 |
| bracket offset from the shaft axis | 0.000 | 0.000 to 0.000 | -1 |

| Result | Value |
| --- | --- |
| worst case gap | 0.2000 to 0.2150 mm |
| mean gap | 0.2075 mm |
| RSS half band | 0.0059 mm, so 0.2016 to 0.2134 mm |
| verdict against 0.200 mm | holds, margin 0.0000 mm |

The floor is exactly the requirement. The sizes give 0.200 mm when the shaft is
at 6.000 mm and the hole at 6.400 mm, and that is the whole margin. The 0.2 mm
is a size result and not a tolerance-controlled gap: it holds only because
nothing locates the bracket in the plane of the hole.

### Fixed with two M3 in clearance holes

The foot needs a fixing. An M3 screw in a 3.4 mm hole allows 0.2 mm of play on
the radius, and a 0.2 mm position tolerance on the hole adds 0.1 mm.

| Contributor | Nominal, mm | Band, mm | Sensitivity |
| --- | --- | --- | --- |
| shaft diameter, 6 h6 | 6.000 | -0.008 to 0.000 | -0.5 |
| foot hole, 6.4 H8 | 6.400 | 0.000 to +0.022 | +0.5 |
| foot hole position, diameter 0.2 | 0.000 | -0.100 to +0.100 | -1 |
| M3 clearance play, 3.4 hole on a 3.0 screw | 0.000 | -0.200 to +0.200 | -1 |

| Result | Value |
| --- | --- |
| worst case gap | -0.1000 to 0.5150 mm |
| RSS minimum gap | -0.0162 mm |
| verdict against 0.200 mm | does not hold, short by 0.3000 mm |

The floor goes through zero. A bracket fixed this way touches the shaft. A
clearance hole cannot locate a part to 0.2 mm, and this chain shows it in two
numbers: the play is 0.2 mm and the requirement is 0.2 mm.

### Dowels and a 6.6 mm hole

Two 3 mm dowels locate the foot, and the clearance hole opens to 6.6 mm. The
nominal gap is then 0.300 mm, which leaves room for the other errors.

| Contributor | Nominal, mm | Band, mm | Sensitivity |
| --- | --- | --- | --- |
| shaft diameter, 6 h6 | 6.000 | -0.008 to 0.000 | -0.5 |
| foot hole, 6.6 H8 | 6.600 | 0.000 to +0.022 | +0.5 |
| dowel hole position, diameter 0.05 | 0.000 | -0.025 to +0.025 | -1 |
| dowel fit play, 3.012 hole on a 2.994 pin | 0.000 | -0.009 to +0.009 | -1 |

| Result | Value |
| --- | --- |
| worst case gap | 0.2660 to 0.3490 mm |
| RSS minimum gap | 0.2803 mm |
| verdict against 0.200 mm | holds, margin 0.0660 mm |

The change costs 0.0000165 kg of aluminium, 0.12 percent of the 0.014292 kg
bracket. It moves the released mass table, so it is reported here and held for the next revision.
Stage 2 made the same choice about the two bracket problems it found.

## Chain 2, the angle at the handle

### As drawn

The bracket puts the two sensor holes at x 18.5 mm, 12 mm apart, so a board
carried there has its centre 18.5 mm from the joint axis. The AS5600 must sit
within 0.5 mm of the axis, over a magnet on the shaft end.

| Item | Value |
| --- | --- |
| sensor offset from the joint axis | 18.5000 mm |
| limit | 0.5000 mm |
| verdict | does not hold |

No angle is computed for this case. A diametric sensor 18.5 mm from the axis
does not read the joint angle at all, so there is no number to put against the
budget. This is the second of the two bracket problems that stage 2 reported.

### Sensor on the axis, 12 bit

| Contributor | Band, degrees | Sensitivity |
| --- | --- | --- |
| AS5600 quantisation, half a count | -0.0439 to +0.0439 | +1 |
| bearing radial play, 37.0 mm lever | -0.0070 to +0.0070 | +1 |
| clamp slip | 0.0000 | +1 |

| Result | Value |
| --- | --- |
| worst case angle error | 0.0509 degrees |
| RSS angle error | 0.0445 degrees |
| verdict against 0.050 degrees | does not hold, over by 0.0009 degrees |

The quantisation is half of the 0.0879 degree count, 0.0439 degrees. The bearing
play is 0.0045 mm on the radius, which is half of the 0.009 mm maximum radial
clearance of a 606, over the 37 mm from the centre of the bearing zone at z 52
to the sensor at z 89. The clamp does not slip, so it adds nothing.

The 12 bit sensor uses 88 percent of the budget on its own. The bearing play
takes the rest and 0.0009 degrees more. A sensor with more bits, or averaging
over two counts, makes the budget reachable.

### Sensor on the axis, 14 bit

| Contributor | Band, degrees | Sensitivity |
| --- | --- | --- |
| 14 bit sensor, half a count | -0.0110 to +0.0110 | +1 |
| bearing radial play, 37.0 mm lever | -0.0070 to +0.0070 | +1 |
| clamp slip | 0.0000 | +1 |

| Result | Value |
| --- | --- |
| worst case angle error | 0.0180 degrees |
| RSS angle error | 0.0130 degrees |
| verdict against 0.050 degrees | holds, margin 0.0320 degrees |

A 14 bit sensor gives 0.0220 degrees per count. That is half the step of the
AS5600 and the budget then has room for the bearing play.

### The shaft twist, reported and not counted

The shaft twists 0.1563 degrees at the 0.26 N m rated torque, from the stage 3
stiffness of 95.31609 N m/rad. That is 3.1 times the angle budget.

It is not in the chain. The sensor sits on the handle side and measures the
handle, so the twist does not change the reading. It changes how far the handle
lags the motor, which P2 must know: the compliance is larger than the sensor
error the loop is written against.

## What the drawing has to carry

| Item | Value | Where |
| --- | --- | --- |
| shaft | 6 h6 | shaft sheet, datum A |
| foot hole | 6.4 H8, or 6.6 H8 with dowels | bracket sheet |
| hub bore | 6 H7 | handle sheet, datum A |
| bearing bore | 17 H7 | housing sheet, datum B |
| pilot bore | 22 H7 | plate sheet, datum B |
| foot location | two 3 mm dowel holes at 0.05, or no fixing in the plane | bracket and housing sheets |
| sensor location | within 0.5 mm of the joint axis | bracket sheet, and it fails as drawn |

The datums and the feature control frames are in `docs/gdt.md`.

## The check can fail

The committed table was given a fault on purpose: the as-drawn worst case
minimum gap was raised from 0.200000 to 0.210000 mm. The check returned code 1
and printed

```
FAIL result clearance_at_foot_hole as_drawn worst case minimum gap value is 0.200000 against committed 0.210000
```

With the table restored it returned code 0 and printed PASS.

## What this does not show

- Bands come from the CAD tolerances, ready to confirm at inspection. The bands are ISO 286
  values and the geometry is CAD.
- No thermal effect. Aluminium and steel expand differently, and a warm joint
  moves every fit in this file.
- No wear, no fretting and no clamp relaxation. The play of a screw in a
  clearance hole grows with use.
- No assembly variation study. This is a stack up on one part at a time, with
  the parts at their extremes.
- No fastener preload. The M3 and M4 joints are treated as play, not as clamps
  that pull a part into place.
- The bearing clearance 0.009 mm is the ISO 5753 normal maximum for a 6 mm
  bore. No bearing datasheet was read for it, so it is an assumption.
