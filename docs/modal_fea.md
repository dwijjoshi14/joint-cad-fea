# Modal FEA

Stage 4 asks the assembly what its first modes are and puts them against the two
rules in `docs/requirements.md`. Every number below comes from

```
python3 tools/modal_fea.py
```

on CalculiX 2.22 and gmsh 4.13.1, both from the FreeCAD 1.0.2 bundle, 2026-12-12.
The table is `docs/modal.csv`. Nothing here is hardware.

## How the model is built

| Item | What this run does |
| --- | --- |
| Geometry | the shaft and the handle, fused in the assembly frame, so the model is the CAD part |
| Mesh | gmsh tetrahedra, 10 node, uniform size, three sizes |
| Element | C3D10, linear elastic, small strain |
| Material | 6061-T6, E 68900 MPa, Poisson 0.33, 2700 kg/m3 |
| Density in the solver | 2.7e-9 t/mm3, so that 1 N is 1 t mm/s2 and a frequency is in Hz |
| Solver | CalculiX 2.22, `*FREQUENCY`, six eigenvalues, ARPACK |
| Units | mm, N, MPa |

The moving body is one solid. The hub bore and the shaft are the same 6 mm, so
the fuse measures 71852.903 mm3, which is the shaft and the handle added with
nothing gained and nothing lost. It weighs 0.194003 kg and its inertia about the
joint axis is 0.000586112921 kg m2, which is the stage 2 number.

Two supports hold it:

| Support | Where | What is fixed |
| --- | --- | --- |
| Coupling | the shaft at z 29 to 39 mm, where the clamp grips the lower flat | all three directions, the joint is cut here |
| Two 606 bearings | the shaft at z 46 to 58 mm, in the housing bore | the radial direction only |

The bearing nodes are held in a cylindrical system about the Z axis, where the
first degree of freedom is radial. A plain X and Y boundary on the same nodes
would also stop the shaft from turning, and the first mode would then come out at
128.8 Hz as a rocking mode instead of the 73.4 Hz torsion mode. The difference
was seen in this run, not guessed.

The frame, the motor and the coupling itself are not in the model. The supports
are fixed nodes. That is the same cut stage 3 made, and the plate is checked below
to show the cut is a stiff one.

## The pipeline is checked before it is used

One model with a closed form answer runs first. If it misses, the run stops and
no mode is reported.

| Check | Finite element | Closed form | Error |
| --- | --- | --- | --- |
| 10 x 10 x 100 mm cantilever, first bending mode | 814.55 Hz | 816.03 Hz | -0.18 percent |

The closed form is 1.8751^2 / (2 pi) times the square root of E I over rho A L^4,
with L 100 mm and I 833.33 mm4.

## The first three modes

Six modes are computed at each mesh size. The first three are the ones
`docs/requirements.md` asks for.

| Mode | 4.0 mm | 3.0 mm | 2.2 mm, reported | What moves |
| --- | --- | --- | --- | --- |
| 1 | 75.78 Hz | 73.71 Hz | 73.37 Hz | the whole handle turns about the joint axis, the hub turns 93 percent as far as the knob |
| 2 | 126.12 Hz | 126.08 Hz | 123.91 Hz | the handle rocks across the axis, 0.8 percent of the knob motion is about the axis |
| 3 | 323.64 Hz | 329.03 Hz | 324.11 Hz | the knob swings about the axis while the hub stands still, the arm bending |

Modes 4, 5 and 6 on the finest mesh are 1368.55 Hz, 2325.87 Hz and 3104.87 Hz.
All three are local to the knob and the arm.

The mode is named from two numbers the run computes from the eigenvector: how
much of the knob motion is about the joint axis, and how far the hub turns
compared with the knob. Both are ratios, so they do not depend on how CalculiX
scaled the mode.

## The first mode against the stage 3 stiffness

The first mode is a torsion mode, so a plain sum says what it should be. Stage 3
measured 95.32 N m/rad on the shaft, and the moving parts are 0.000586112921 kg
m2.

| Quantity | Value |
| --- | --- |
| Stage 3 shaft, 95.32 N m/rad over the 35 mm gauge to the upper flat | 64.18 Hz |
| Same shaft over the 25 mm from the clamp face to the hub | 75.94 Hz |
| Model, finest mesh | **73.37 Hz** |
| Stiffness the model implies over those 25 mm | 124.6 N m/rad |
| Plain 6 mm shaft over 25 mm, G pi d^4 / 32 L | 131.8 N m/rad |

The model sits inside the band and 5.5 percent under the plain shaft, which is
the shear in the hub. The mode is at the stiff end of the band and not the soft
end because the hub grips the shaft from z 64, so the spring is 25 mm long and
not the 35 mm of the stage 3 gauge.

## Separation

`docs/requirements.md` has two rules for the first mode, and the run reports
both.

| Rule | Value | First mode | Ratio or distance | Verdict |
| --- | --- | --- | --- | --- |
| Above 10 times the 0.81 Hz position loop | 8.10 Hz | 73.37 Hz | 9.06 times | clear |
| At least 20 percent from the 205 Hz anti resonance | 164 to 246 Hz is not allowed | 73.37 Hz | 64.2 percent | clear |

Neither rule binds. The first mode is nine times the loop and it is far below
the anti resonance band. The closest of all six modes to 205 Hz is mode 2 at
123.91 Hz, 39.6 percent away, so the band is empty.

The anti resonance rule is the one that would bind first if the shaft were
stiffer: mode 1 rises with the square root of the stiffness, and at 205 Hz it
would be inside the band on the way past.

## The inertia reading

Stage 2 left a question open. The control model assumes 0.00015 kg m2 for a hand on
a 30 mm knob, and the drawn handle is 0.000586090029 kg m2, 3.91 times as much.
Two readings were possible.

**This run uses the drawn 0.000586112921 kg m2 and settles the reading: 0.00015
is the hand alone.** The drawn handle on its own is already 3.91 times that
number, and a hand cannot make the turning mass smaller. 0.00015 kg m2 is 0.040
kg at the 60 mm grip radius, 0.167 kg at the 30 mm knob, and the drawn knob alone
is 0.153 kg.

The joint is therefore 3.91 times heavier than the control model assumes. That
does not move the verdict above, because a mode goes as one over the square root
of the inertia: with 0.00015 kg m2 the first mode would sit near 145 Hz, which
clears both rules too. It does change the plant gain and the damping P2 has to
tune, and P2 has to use 0.000586 kg m2 and not 0.000150.

## Mesh convergence

| Case | Number | Change from 3.0 to 2.2 mm |
| --- | --- | --- |
| moving body | mode 1 | 0.46 percent |
| moving body | mode 2 | 1.73 percent |
| moving body | mode 3 | 1.50 percent |
| plate | mode 1 | 0.39 percent |
| plate | mode 2 | 0.33 percent |
| plate | mode 3 | 0.35 percent |

The check fails above 5 percent and it passes. Mode 1 moves 3.2 percent from the
coarsest mesh to the finest, in one direction, so the answer is settled.

The committed table is compared at 1 percent on the first three modes, which are
the ones the requirement is judged on. Modes 4 to 6 are in `docs/modal.csv` as
information only: they are local to the knob and the arm, and the coarse mesh
moves mode 6 by 1.1 percent, which is the same size as the meshing error.

## The frame under the joint

A fixed base is only honest if the base is stiff. The mount plate is run as its
own case on three meshes, fixed at the four M5 frame holes:

| Mesh | Mode 1 | Mode 2 | Mode 3 |
| --- | --- | --- | --- |
| 5.0 mm | 4164.33 Hz | 6634.28 Hz | 6641.42 Hz |
| 3.5 mm | 4124.13 Hz | 6571.43 Hz | 6573.41 Hz |
| 2.5 mm | 4108.18 Hz | 6550.10 Hz | 6550.70 Hz |

The plate's first mode is 4108 Hz, 56 times the joint's 73.37 Hz. A fixed base is
a fair support for this joint, and the standoffs and the housing between them are
a limit this run does not cover.

## What stage 4 found

1. The first mode is 73.37 Hz, a torsion mode of the handle on the shaft. It is
   9.06 times the 8.1 Hz loop and 64 percent from the 205 Hz anti resonance, so
   both rules in `docs/requirements.md` pass with room.
2. The mode matches the stage 3 stiffness. The band from the measured 95.32 N m/rad
   is 64.18 to 75.94 Hz and the model sits at 73.37 Hz, inside it, with the
   implication that the hub grips the shaft from z 64 and the spring is 25 mm
   long and not the 35 mm of the stage 3 gauge.
3. The bearing support matters to the answer and the model gets it right by
   holding the shaft radially and leaving it free to turn. Holding X and Y on the
   same nodes, which is the obvious way to write it, gives 128.8 Hz and a
   rocking mode, and that is wrong by 76 percent.
4. The joint is 3.91 times the inertia the control model assumes. The first mode
   would be near 145 Hz at 0.00015 kg m2, so the verdict is the same, but the
   drawn mass is what P2 has to use.
5. The second mode at 123.91 Hz is the handle rocking across the axis, and the
   third at 324.11 Hz is the arm bending. Neither is near the anti resonance.

## What stage 4 does not show

- It does not show the frame, the motor or the coupling joint. The supports are
  fixed nodes at the coupling clamp face and at the bearing bores.
- It does not show the bearing stiffness. A 606 bearing is a stiff radial spring
  of finite stiffness and this model makes it rigid.
- It does not show damping. Eigenfrequencies are undamped, and no mode has a
  measured width.
- It does not show the joint at any position but the one drawn, with the arm
  along +X. A mode that depends on the arm angle is not covered.
- It does not show a printed or measured part. The material is a datasheet, the
  geometry is CAD, and nothing has been made.
