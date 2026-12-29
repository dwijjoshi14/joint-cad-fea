#!/usr/bin/env python3
"""Plot the committed result tables. No FreeCAD needed.

    python3 tools/plot_results_tables.py

Writes docs/results-tables.png from docs/fea.csv, docs/modal.csv,
docs/clearances.csv and docs/mass_properties.csv. Those tables are the
committed output of the FreeCAD and CalculiX runs described in the
README; this script only draws them, so the picture cannot disagree
with the tables. Nothing here was measured on a real part: no part has
been machined. The safety factors are linear elastic FEA results on the
drawn geometry, and the modal frequencies are FEA results, not a
measured resonance.
"""

import csv
import pathlib
import sys
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
OUT = DOCS / "results-tables.png"


def read(name):
    with (DOCS / name).open(newline="") as handle:
        return list(csv.DictReader(handle))


def main() -> int:
    fea = read("fea.csv")
    modal = read("modal.csv")
    clearances = read("clearances.csv")
    mass = read("mass_properties.csv")

    fig, axes = plt.subplots(2, 2, figsize=(11, 7))

    # Safety factor against mesh size, one line per load case. The plate
    # case sits far above the shaft cases, so the axis is log scale.
    ax = axes[0][0]
    by_case = defaultdict(list)
    for row in fea:
        if row["metric"] == "safety_factor":
            by_case[row["case"]].append(
                (float(row["mesh_mm"]), float(row["value"])))
    for case, points in sorted(by_case.items()):
        points.sort(reverse=True)  # coarse mesh first
        ax.plot([p[0] for p in points], [p[1] for p in points],
                marker="o", label=case)
    ax.set_yscale("log")
    ax.set_xlabel("mesh size (mm)")
    ax.invert_xaxis()  # finer mesh to the right
    ax.set_ylabel("safety factor on 276 MPa yield")
    ax.set_title("Static FEA safety factor by mesh (CalculiX table)",
                 loc="left", fontsize=10)
    ax.legend(frameon=False, fontsize=8)

    # First six modes of the moving assembly at each mesh size.
    ax = axes[0][1]
    by_mesh = defaultdict(list)
    for row in modal:
        if row["case"] == "moving_assembly":
            by_mesh[float(row["mesh_mm"])].append(
                (int(row["mode"]), float(row["frequency_hz"])))
    for mesh, points in sorted(by_mesh.items(), reverse=True):
        points.sort()
        ax.plot([p[0] for p in points], [p[1] for p in points],
                marker="o", label=f"{mesh:g} mm mesh")
    ax.set_yscale("log")
    ax.set_xticks(range(1, 7))
    ax.set_xlabel("mode number")
    ax.set_ylabel("frequency (Hz)")
    ax.set_title("Modal FEA, moving assembly (not measured)",
                 loc="left", fontsize=10)
    ax.legend(frameon=False, fontsize=8)

    # The tightest clearances. The 0.200 mm shaft to bracket gap is the
    # one the stack up says holds with margin 0 as drawn.
    ax = axes[1][0]
    gaps = sorted(
        (float(r["value_mm"]), f"{r['a']} to {r['b']}")
        for r in clearances if r["kind"] == "clearance")[:8]
    ax.barh([g[1] for g in gaps], [g[0] for g in gaps], color="#1f4fd8")
    for i, (value, _name) in enumerate(gaps):
        ax.text(value + 0.05, i, f"{value:.3f} mm", va="center",
                fontsize=8)
    ax.set_xlabel("clearance (mm)")
    ax.set_title("Tightest assembly clearances (drawn geometry)",
                 loc="left", fontsize=10)

    ax = axes[1][1]
    parts = [r["part"] for r in mass]
    masses = [float(r["mass_kg"]) * 1000 for r in mass]
    ax.bar(parts, masses, color="#15803d")
    for i, value in enumerate(masses):
        ax.text(i, value + 4, f"{value:.0f} g", ha="center", fontsize=8)
    ax.set_ylabel("mass (g), 6061-T6 at 2700 kg/m3")
    ax.set_title("Part mass from the FreeCAD table", loc="left",
                 fontsize=10)
    ax.tick_params(axis="x", labelrotation=20, labelsize=8)

    for ax in axes.flat:
        ax.grid(True, color="#d8dce2", linewidth=0.6)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)

    fig.suptitle("Joint results plotted from the committed CSV tables. "
                 "FEA and CAD output, no part machined or measured.",
                 fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(OUT, dpi=160)
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
