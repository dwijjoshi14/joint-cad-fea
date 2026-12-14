# Plan

Six days. One commit per day, each one ends with a green build.

| Day | Work | State |
| --- | --- | --- |
| 1 | Requirements, parameters, part files, headless STEP export, mass table | done |
| 2 | Assembly, mates, motion range, interference, BOM, moving inertia | done |
| 3 | Static FEA, three load cases, mesh convergence | done |
| 4 | Modal FEA, first three modes, separation check | done |
| 5 | Drawing, datums, GD&T, tolerance stack up | done |
| 6 | Report, package, PDF drawing, portfolio notes | done |

## Day 1, what it had to do

- `docs/requirements.md`: envelope, load cases, stiffness target, interfaces.
- `params/joint.json`: the same numbers as `tandem-control-model`, each with a
  source, so a disagreement between the two is a bug in one of them.
- Five parts: mount plate, bearing housing, shaft, handle, encoder bracket.
- `tools/export_step.py` rebuilds every part with `freecadcmd`, writes STEP and
  a mass properties table.
- A test that rebuilds and compares volume and mass with the committed table
  within 0.1 percent.

## Day 2, what it had to do

- `cad/assembly.py`: the five parts in one frame, placements derived from the
  part scripts and the motor interface. Motor and coupling added as reference
  envelopes, because a clearance check needs something to check against.
- `tools/export_assembly.py`: six mates, fifteen clearance pairs at 24 positions
  of a full turn, the BOM, and the inertia about the joint axis.
- A test that the assembly matches the committed BOM and clearance table, that
  every non contact pair holds 0.2 mm, and that every machined mass adds up.
- `docs/assembly.md`: the frame, the tables, and what the assembly found.

## Day 3, what it had to do

- `fea/mesh.py`: mesh a STEP part with gmsh at a given element size, and find
  the nodes a boundary condition sits on from their coordinates.
- `tools/static_fea.py`: the three load cases from `docs/requirements.md`, each
  one solved on three meshes with CalculiX, plus two closed form checks that
  have to pass before any case is reported.
- `docs/static_fea.md`: the boundary conditions, the load path, the tables and
  what the run found.
- A test that every case has three meshes, that every number the requirement is
  judged on settles inside 5 percent, and that the safety factors stay above 2.

## Day 4, what it had to do

- `fea/modal.py`: the CalculiX frequency step and the reader for the modes, in
  the same units and from the same mesh as day 3.
- `tools/modal_fea.py`: the shaft and the handle fused into the moving body in
  the assembly frame, held at the coupling clamp face and at the two bearing
  bores, six modes on three meshes, plus a cantilever with a closed form first
  mode that has to pass before any mode is reported.
- The mount plate as its own case, to show a fixed base is a stiff support.
- `docs/modal_fea.md`: the model, the tables, the separation against the 8.1 Hz
  loop and the 205 Hz anti resonance, and what the run found.
- A test that the first mode is above the loop, that every reported mode is 20
  percent from the anti resonance, that every mode settles inside 5 percent, and
  that the first mode matches the day 3 stiffness.

## Day 6, what it had to do

- `docs/report.md`: the question, one table of fourteen requirements with a
  verdict against each, the results, the five changes the design still needs,
  the nine limits, and the next five steps.
- `cad/pdf.py`: a vector PDF writer for the A3 sheets, standard library only. It
  reads the SVG the sheet kit writes and gives one A3 page per sheet.
- `cad/summary.py` and `tools/make_summary.py`: one A3 page with six panels and a
  short banner, every bar read from a CSV table, so the picture cannot disagree
  with the tables. The banner is committed and it is the picture in the README.
- `tools/make_pdf.py`: seven A3 pages, the six sheets and the summary, written to
  `docs/joint-drawing-set.pdf` in under a second, so a reader needs no converter.
  The PDF is build output; CI writes it and uploads it with the package.
- `tools/package.py`: the report, the PDF, the sheets and every table in one
  deterministic zip, built from an explicit file list.
- `docs/portfolio.md`: what the project shows, the two minute demo, the questions
  it invites, and what not to claim.
- A test that the summary agrees with `params/joint.json`, that the PDF is seven
  A3 pages, that the zip holds every file on the list, and that every link in the
  report points at a file.

## Day 6, what it cut

- No new analysis. The report and the picture carry numbers that were already
  measured, and no number moved on day 6.
- No site and no hosted page. The deliverables are files in the repository: the
  PDF, the picture, the report and the zip.
- The zip is not committed and not signed. CI writes it and uploads it, and git
  already carries every file in it.
- The PDF and the PNG are not committed either, because both are binary and the
  repository carries their source: the banner is committed as SVG, which a browser
  draws, the summary page is rebuilt from the tables, and the six part sheets are
  rebuilt from the solids.
- The PDF uses the standard Helvetica font and not the DejaVu the SVG names, so a
  centred label can sit a fraction of a millimetre differently. The glyphs on the
  sheets are strokes, so the GD&T symbols do not depend on the font.
- The PNG needs Pillow. Without it the SVG and the PDF are still written, and the
  committed banner is what the README shows.
- The portfolio notes are notes. They are not a case study and they have no
  screenshots of a part, because there is no part.

## Day 5, what it had to do

- `cad/drawing.py`: an A3 sheet builder, six ISO 1101 glyphs, dimension lines,
  datum triangles and feature control frames.
- `cad/sheets.py`: the six sheets, built from measurements of the solid.
- `tools/make_drawing.py`: measure every part, draw the six sheets from those
  measurements, and check every dimension against the committed table and every
  fit against `params/joint.json`.
- `docs/gdt.md`: the datum scheme, the five fits, the twenty feature control
  frames, and what the drawing found.
- `tools/stack_up.py`: the 0.2 mm radial gap at the bracket foot hole and the
  0.05 degree angle at the handle, each as a worst case and an RSS, with three
  cases per chain.
- `docs/tolerance_stack_up.md` and `docs/stack_up.csv`: the contributors, the
  results and the recommended changes.
- A test that the six sheets are closed SVG, that 77 dimensions are on the table
  with a number, that the five fits are drawn, and that the bands match the
  parameters.

## Day 5, what it cut

- No part is made. The drawing is checked against the solid, not against a part,
  and no dimension has been inspected.
- No surface finish, no heat treatment, no material certificate, no thread
  callout and no inspection plan.
- No assembly drawing with a bill of materials balloon set. JC-100 carries the
  datums and the two chains, not every joint.
- The three shape changes the drawing found are reported, not made: two dowels
  and a 6.6 mm foot hole, the sensor moved onto the axis, and a clamp or a pin on
  the handle hub. Each one moves the mass table.

## Day 4, what it cut

- No frame, motor or coupling joint in the model. The supports are fixed nodes
  at the coupling clamp face and at the bearing bores, and the plate is run on
  its own to check that this cut is a stiff one.
- No bearing stiffness. A 606 bearing is a stiff radial spring of finite
  stiffness, and this model makes it rigid.
- No damping and no measured mode. The frequencies are undamped, and no mode has
  a measured width.
- No sweep of the handle angle. Only the drawn position with the arm along +X
  is run.

## Day 3, what it cut

- No fatigue, no contact, no preload. The frame screws are fixed nodes and the
  motor screws are a smoothed torque patch.
- No handle. The knob deflection needs it, so only the shaft's share of that
  number is reported.
- No fillet at the step where each flat ends. The peak there does not settle
  with the mesh, and the run reports it as a number that needs a fillet rather
  than hiding it.

## Day 2, what it cut

- No fasteners drawn. Screw lengths in the BOM are nominal and no thread is
  checked.
- No bearings drawn. A bearing bore is a fit, so it is zero clearance whatever
  the solid looks like.
- No part reshaped. The assembly found two bracket problems and reported them
  instead of redrawing the part under the mass table.

## Day 1, what it cut

- No assembly. The parts are built in their own coordinates and do not meet yet.
  Day 2 puts them together.
- No fillets. They change the mass and the stress, and both are easier to add
  once the shape is fixed.
- The motor is not modelled. Its interface is measured from the vendor STEP and
  recorded in `params/joint.json`; the vendor file is not committed.
