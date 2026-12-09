# Results

Every number here is produced by this repository on the date and commit stated.
Nothing has been measured on a printed part.

## Day 1, 2026-12-09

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

### What day 1 does not show

- It does not show the parts fit together. There is no assembly, so there is no
  interference check and no motion range.
- It does not show the parts are strong or stiff. No FEA yet, and no hand
  calculation either.
- It does not show a manufacturable part. No drawing, no tolerance, no datum.
- The mass is not a measurement. No part exists.
- The motor interface is from a vendor model, not from a motor on the bench.
