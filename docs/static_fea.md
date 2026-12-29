# Static FEA

Stage 3 loads the mount plate and the shaft with the three cases in
`docs/requirements.md` and solves each one on three meshes. Every number below
comes from

```
python3 tools/static_fea.py
```

on CalculiX 2.22 and gmsh 4.13.1, both from the FreeCAD 1.0.2 bundle, 2026-12-11.
The table is `docs/fea.csv`. Nothing here is hardware.

## How the model is built

| Item | What this run does |
| --- | --- |
| Geometry | the STEP files from `tools/export_step.py`, so the model is the CAD part |
| Mesh | gmsh tetrahedra, 10 node, uniform size on the part, no local refinement |
| Element | C3D10, linear elastic, small strain |
| Material | 6061-T6, E 68900 MPa, Poisson 0.33, yield 276 MPa |
| Solver | CalculiX 2.22, direct sparse, no contact |
| Units | mm, N, MPa |

Three mesh sizes per part. The coarse mesh is not there to save time. It is
there so the run can show the answer stops moving.

## The pipeline is checked before it is used

Two models with a closed form answer run first. If they miss, the run stops and
no case is reported.

| Check | Finite element | Closed form | Error |
| --- | --- | --- | --- |
| 1000 N on a 10 x 10 x 100 mm bar, extension | 0.014457 mm | 0.014514 mm | -0.39 percent |
| Same bar, stress in the uniform middle | 10.296 MPa | 10.000 MPa | +2.96 percent |
| 0.52 N m on a 6 x 40 mm cylinder, twist | 0.006308 rad | 0.006311 rad | -0.05 percent |

The stress check is looser than the other two because a finite element stress is
read at an integration point inside the element, not on its surface.

## Case 1, motor stall torque

1.38 N m about the joint axis, put on the motor seating face. The four M5 frame
screws are fixed. The torque is spread over the seating ring, r 11 to 16 mm,
because the motor screws that carry it are not drawn.

| Mesh, mm | Elements | Peak stress, MPa | Away from the face, MPa | Safety factor |
| --- | --- | --- | --- | --- |
| 5.0 | 4166 | 3.427 | 0.128 | 2160 |
| 3.5 | 10572 | 3.464 | 0.119 | 2328 |
| 2.5 | 27192 | 2.970 | 0.114 | 2418 |

Deflection of the motor seating face:

| Mesh, mm | Mean, mm | Worst point, mm | Tilt, deg | Pilot bore ovality, mm |
| --- | --- | --- | --- | --- |
| 5.0 | 0.000074 | 0.000138 | 0.000012 | 0.000018 |
| 3.5 | 0.000066 | 0.000126 | 0.000012 | 0.000015 |
| 2.5 | 0.000060 | 0.000103 | 0.000003 | 0.000012 |

The requirement is a safety factor above 2 and a pilot face deflection under
0.2 mm. The plate answers with 2418 and 0.0001 mm. It is not close. Both of these
are bounds and not settled values, for the reason in the convergence section.

The peak stress in the first table sits on the edge of the load ring, where the
traction jumps from zero to its full value. That peak is the model, not the
part. The number used for the safety factor is read at least 10 mm away from the
seating face and the frame screws, and it settles at 0.114 MPa.

These deflections are real but they are about 0.0001 mm, the same size as the
meshing error of a part that barely bends. Their last digit moves with the mesh,
so the run reports them as a bound and does not claim a converged value.

## Case 2, handle push

200 N along the shaft, as a pressure on the top face. The coupling end is
clamped, the clamp face at z 10 to 20 mm is fixed.

| Mesh, mm | Elements | Shortening, mm | Peak stress, MPa | Away from the faces, MPa | Safety factor |
| --- | --- | --- | --- | --- | --- |
| 1.5 | 3195 | -0.005532 | 13.133 | 11.357 | 24.3 |
| 1.0 | 9866 | -0.005434 | 15.645 | 9.750 | 28.3 |
| 0.7 | 27056 | -0.005391 | 17.651 | 9.929 | 27.8 |

The nominal stress is 200 N over 28.27 mm2, 7.07 MPa. The middle of the shaft
reads 7.14 MPa, which is the check that the load path is right. The 9.9 MPa
number is higher because it still sits near the sharp step where the flat ends.

The shaft carries the push. The knob deflection in the requirement needs the
handle, and the handle is not in this model, so this table is the shaft's share
of that number and not the whole of it.

## Case 3, clamp torque

0.52 N m through the shaft, twice the 0.26 N m rated torque. The coupling end is
clamped and the torque is put on the upper flat at z 50 to 60 mm.

| Mesh, mm | Elements | Twist, deg | Stiffness, N m/rad | Peak stress, MPa | Away from the faces, MPa | Safety factor |
| --- | --- | --- | --- | --- | --- | --- |
| 1.5 | 3195 | 0.31424 | 94.81 | 25.869 | 20.121 | 13.7 |
| 1.0 | 9866 | 0.30957 | 96.24 | 38.413 | 20.617 | 13.4 |
| 0.7 | 27056 | 0.31258 | 95.32 | 36.107 | 20.824 | 13.3 |

The closed form for a plain 6 mm shaft over the same 35 mm gauge is 94.1 N m/rad
and 12.3 MPa at the surface. The flats cost about 1 percent of the stiffness,
and the 20.8 MPa von Mises is the 12.3 MPa shear written in the von Mises form,
which is 21.3 MPa. The model is right.

The clamp force and the slip limit are a sum, not a finite element result,
because slip is a contact question this model does not answer:

| Item | Value | Where it comes from |
| --- | --- | --- |
| M3 at 2.5 N m, nut factor 0.2 | 4167 N clamp force | T = K F d |
| Slip capacity, friction 0.2, 2.5 mm contact radius | 2.083 N m | mu F r |
| Needed, twice the rated torque | 0.52 N m | `docs/requirements.md` |
| An 8.8 M3 proof load | 2917 N, so 1.458 N m | 2.8 times what is needed |
| Shaft stress under the clamp torque | 20.8 MPa | this table |

The friction coefficient and the nut factor are assumptions. They are marked as
such in `params/joint.json`, and the margin survives the weaker of the two.

## Mesh convergence

| Case | Number | Change from 1.0 to 0.7 mm |
| --- | --- | --- |
| shaft, push | shortening | 0.8 percent |
| shaft, push | stress away from the faces | 1.8 percent |
| shaft, clamp | twist | 1.0 percent |
| shaft, clamp | stiffness | 1.0 percent |
| shaft, clamp | stress away from the faces | 1.0 percent |

The check fails above 5 percent between the last two meshes, and it passes.

Three numbers are reported and not asked to settle. A peak on a sharp edge or on
the edge of a load patch has no finite value in a linear elastic model, so
refining the mesh only sharpens it. The plate's stress is a different case: it is
real, but it is 0.04 percent of yield and the mesh under it is not reproducible.

| Number | Why it does not settle |
| --- | --- |
| peak stress over the whole part | the load or the clamp ends on a sharp edge |
| plate deflections | about 0.0001 mm, the size of the meshing error itself |
| plate stress away from the face, and its safety factor | 0.114 MPa, and a re-mesh moves it a few percent |

### The plate case is a bound, and why

gmsh does not build the same mesh twice. Four runs of the same STEP file at
3.5 mm, with the element count pinned to one thread, gave 10542, 10543, 10551 and
10574 elements. The plate's stress follows the mesh: 0.1185 MPa on the mesh this
table was written on, 0.1222 MPa on a re-run, 0.1141 MPa at 2.5 mm. A number that
moves 3 percent on its own cannot be checked at 1 percent, so the plate's stress
and the safety factor that follows from it are reported as bounds and compared
at 10 percent. That still catches a change of load, material or boundary
condition. The shaft cases do settle, and they are compared at 1 percent.

## What stage 3 found

1. All three load cases pass with a wide margin. The plate is 2418 times the
   yield strength, the shaft in push is 27.8 times and the shaft in torsion is
   13.3 times.
2. The plate is much stronger than the load needs. It moves by 0.0001 mm under
   the stall torque, so its 8 mm thickness is set by the screw spacing and the
   stiffness of a bolted joint, not by this load.
3. The shaft is three times softer in torsion than the control model assumes.
   The model applies G pi d^4 / (32 L) with G 79.3 GPa, which is steel. The
   drawn shaft is 6061-T6 at 25.9 GPa, and the formula gives 81.9 N m/rad
   instead of 250. The run measures 95.3 N m/rad over a 35 mm gauge. Stage 4 needs
   this number, because it sets the first mode.
4. The sharp steps where the two flats end are the only places that show a
   serious stress: 17.7 MPa in push and 36.1 MPa in torsion. They do not settle
   with the mesh. No fillet is drawn, so these edges need one before a drawing.

## What stage 3 does not show

- It does not show fatigue. Every load case is one static application.
- It does not show a bolted joint. The frame screws are fixed nodes and the
  motor screws are a smoothed torque patch, so no preload, no contact and no
  local bearing stress are in the model.
- It does not show the knob deflection. The handle is not in the model.
- It does not show a sideways push on the knob. The requirement is a push along
  the shaft, and that is what this model applies.
- It does not show the real part. The material is a datasheet value, the geometry
  is CAD, and nothing has been printed or tested.
- It is not a certification. It is a linear elastic estimate with a stated mesh,
  a stated material and a stated load path.
