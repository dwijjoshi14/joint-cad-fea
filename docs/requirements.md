# Requirements

The joint is the one that `tandem-control-model` simulates and TANDEM-SIM
models: one degree of freedom, a maxon EC-i 40 on one side, a handle on the
other, and a 6 mm shaft between them.

This file fixes what the design must hold. Stage 1 writes it before any part is
drawn, so a part that breaks an interface is a bug, not a preference.

## Interfaces that must not change

| Interface | Value | Source |
| --- | --- | --- |
| Motor pilot diameter | 22.0 mm | maxon STEP model 496654_ec-i40_70w_a.stp, measured in FreeCAD 1.0.2 |
| Motor bolt circle | 32.0 mm, 4 holes | same STEP model |
| Motor screw size | M2.5, 2.7 mm clearance | same STEP model, 2.5 mm holes |
| Motor shaft | 6.0 mm, 18.5 mm long | same STEP model |
| Coupling shaft | 6.0 mm h6 | handoff section 5 |
| Clamp face distance | 40.0 mm | handoff section 5, and the length in the control model's stiffness formula |
| Handle knob | 30.0 mm diameter | handoff section 5 |
| Bearing | 606, 6 x 17 x 6 mm, two | SKF catalogue |

The pilot is the locating feature. The four screws clamp, they do not locate.
A pilot bore that is loose by 0.1 mm moves the shaft axis by 0.1 mm, and that
error goes straight into the coupling misalignment.

## Envelope

| Item | Limit |
| --- | --- |
| Mount plate | 100 x 100 x 8 mm |
| Bearing housing | 50 x 50 x 18 mm |
| Overall height, plate face to knob top | under 160 mm |
| Handle sweep radius | 75 mm from the joint axis |
| Mass, moving parts | under 0.5 kg |

## Load cases

The drive current limit is 6 A. P2 fixes the real limit; until then this is an
assumption and it is marked as one in `params/joint.json`.

| Case | Load | Pass criterion |
| --- | --- | --- |
| Motor stall | 5 times 6 A times Kt 0.0461 N m/A, 1.38 N m, on the mount | safety factor above 2, pilot face deflection under 0.2 mm |
| Handle push | 200 N on the knob along the shaft, worst direction | no yield, knob deflection under 1 mm |
| Clamp preload | M3 clamp screw at 2.5 N m on the shaft flat | no slip at 2 times rated torque, 0.26 N m |

## Stiffness and dynamics

| Item | Target | Why |
| --- | --- | --- |
| Coupling stiffness | 250 N m/rad | the value the control model uses, G pi d^4 / (32 L) |
| First mode | above 8.1 Hz, 10 times the 0.81 Hz position loop | a mode near the loop makes the loop unstable |
| First mode | at least 20 percent away from 205 Hz | the shaft anti resonance the control model already has |
| Angle error at the handle | under 0.05 degrees | the encoder noise budget |

The first mode rule has two sides, and stage 4 reports which one binds.

## What this file does not fix

- The motor is not bought. The interface comes from the vendor STEP model, not
  from a part on the bench.
- The drive current limit is an assumption until P2 sets it.
- Nothing here is a tolerance yet. Stage 5 turns these numbers into a drawing.
