# Plan

Six days. One commit per day, each one ends with a green build.

| Day | Work | State |
| --- | --- | --- |
| 1 | Requirements, parameters, part files, headless STEP export, mass table | done |
| 2 | Assembly, mates, motion range, interference, BOM, moving inertia | not started |
| 3 | Static FEA, three load cases, mesh convergence | not started |
| 4 | Modal FEA, first three modes, separation check | not started |
| 5 | Drawing, datums, GD&T, tolerance stack up | not started |
| 6 | Report, package, PDF drawing, portfolio notes | not started |

## Day 1, what it had to do

- `docs/requirements.md`: envelope, load cases, stiffness target, interfaces.
- `params/joint.json`: the same numbers as `tandem-control-model`, each with a
  source, so a disagreement between the two is a bug in one of them.
- Five parts: mount plate, bearing housing, shaft, handle, encoder bracket.
- `tools/export_step.py` rebuilds every part with `freecadcmd`, writes STEP and
  a mass properties table.
- A test that rebuilds and compares volume and mass with the committed table
  within 0.1 percent.

## Day 1, what it cut

- No assembly. The parts are built in their own coordinates and do not meet yet.
  Day 2 puts them together.
- No fillets. They change the mass and the stress, and both are easier to add
  once the shape is fixed.
- The motor is not modelled. Its interface is measured from the vendor STEP and
  recorded in `params/joint.json`; the vendor file is not committed.
