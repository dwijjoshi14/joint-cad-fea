# Portfolio notes

Notes for anyone who shows this project, and for anyone who reads it in an
interview. Short version below, then the three claims with the file that carries
each one, then what the project invites, then what not to say.

## Short version

I designed the mechanical half of a one degree of freedom haptic handle: a
maxon EC-i 40 on one side, a 30 mm knob on the other, a 6 mm aluminium shaft
between them, and five machined parts around it. Two questions had to be answered
before the parts could exist: does the joint carry the load and turn fast enough
without a mode near the 0.81 Hz position loop, and does it hold a 0.2 mm gap and
a 0.05 degree angle budget as a tolerance. Both answers are in the repository as
commands that print tables, not as screenshots.

The project is six commands and one PDF. `python3 tools/make_pdf.py` writes the
seven page drawing set, `docs/results-at-a-glance.svg` is the banner above, and
`docs/results-summary.svg` is the one page that carries every result. The report,
`docs/report.md`, is the argument.

## Three claims, and the evidence for each

1. **The CAD is an artefact and not a screenshot.** Five parts are built from
   primitives in `cad/`, exported headless to STEP with FreeCAD 1.0.2, and
   checked against a committed mass table within 0.1 percent. The check was given
   a false table on purpose and returned a failure that names the number.
   Evidence: `tools/export_step.py`, `docs/mass_properties.csv`, CI run 36.

2. **The FEA checks itself before it reports a case.** A bar in tension, a
   cylinder in torsion and a cantilever are solved next to the real cases, and
   the run stops if any of the three misses its closed form by more than 5
   percent. The real cases then run on three meshes, and the numbers the
   requirement is judged on have to settle. Evidence: `docs/static_fea.md`,
   `docs/modal_fea.md`.

3. **The drawing cannot disagree with the part.** Every dimension on the six A3
   sheets is measured on the built solid, 77 of them, and every fit string is
   compared with `params/joint.json`. That is why the drawing found the plain
   hub bore: a stack up that starts at the drawing cannot ignore a missing
   feature. Evidence: `docs/dimensions.csv`, `docs/gdt.md`,
   `docs/tolerance_stack_up.md`.

## The findings, because they are the work

A portfolio that only shows a green table shows a table. The five findings are
the interesting part, and each one has a number:

- The 0.200 mm gap at the bracket foot is a size result and not a tolerance
  result. It has a margin of zero, and the two obvious ways to fix the foot both
  eat the gap: two M3 in clearance holes give -0.100 mm, two dowels and a 6.6 mm
  hole give 0.266 mm.
- The angle budget cannot be met as drawn, because the sensor sits 18.5 mm off
  the joint axis against a 0.5 mm limit, and a 12 bit sensor on the axis is
  0.0009 degrees over the budget on its own.
- The handle hub is plain, so the handle carries no torque in the drawing, while
  the clamp case in the FEA assumes a screw on the shaft flat.
- The drawn joint is 3.91 times the inertia and about three times softer than the
  control model assumes, and both numbers have to go back into P2.
- The bearing bore is 17 H7 on a 17.000 bearing, a fit that creeps.

## The two minute demo

1. Open `docs/joint-drawing-set.pdf`. Say that the pages are generated from
   measurements, so a page cannot lie about a part.
2. Go to page 7, the summary. Point at the clearance panel and the 0.2 mm line
   that the tightest bar touches exactly.
3. Point at the chain 1 panel, where the M3 bar goes through zero.
4. Run `python3 tools/stack_up.py --check`, then break one number in
   `docs/stack_up.csv` and run it again. It prints one line that names the number
   and returns 1.
5. Close on `docs/report.md` section 5: five changes, each with a cost, none of
   them made.

## Questions this invites, and the honest answer

- **"Did you make the part?"** No. There is no printed bracket and no machined
  plate. The numbers are CAD and solver output, and the report says so in
  section 7.
- **"Is this a real FEA?"** It is CalculiX on gmsh meshes with three mesh sizes
  per case, and the pipeline reproduces a bar, a cylinder and a cantilever before
  it reports anything. It is linear elastic and static, with no contact and no
  preload.
- **"Which tool did you use?"** FreeCAD 1.0.2, gmsh 4.13.1 and CalculiX 2.22, all
  free, all from the FreeCAD release bundle. SolidWorks was not used, and there
  is no paid licence in the chain.
- **"Why is the drawing generated?"** Because a hand made drawing can disagree
  with the part, and a generated one cannot: the same numbers go to the sheet, to
  the CSV and to the stack up. The cost is that the sheet is plain: no title block
  artwork, no ballooned assembly drawing.
- **"What would you do with another week?"** Section 8 of the report: make the
  five changes, add the fillet, put the handle in the static model, print one
  bracket, and hand the drawn inertia and stiffness to the control model.

## What not to claim

- Designed in FreeCAD, validated by FEA and clearance checks, and ready for machining and inspection.
- Not a production drawing. There is no thread callout, no surface finish, no
  heat treatment, no material certificate and no inspection plan.
- Not a tolerance study of a real process. It is a drawing stack up with design
  position tolerances and no thermal or wear term.
- Not a verification of the control model. It disagrees with it in two places
  on purpose, and both disagreements are reported.

## Files a reader needs

| File | What it is |
| --- | --- |
| `docs/report.md` | the report, from the question to the next step |
| `docs/joint-drawing-set.pdf` | seven A3 pages: six sheets and the summary |
| `docs/results-at-a-glance.svg` | the banner: the four numbers that decide it |
| `docs/results-summary.svg` and `.png` | the one picture, drawn from the tables |
| `docs/results.md` | every result, with the date, the command and the commit |
| `docs/tolerance_stack_up.md` | the two chains, the contributors and the fixes |
| `docs/plan.md` | what each day had to do, and what each day cut |
| `README.md` | how to run it, and the limits |
