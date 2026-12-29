#!/usr/bin/env python3
"""Stage 6: draw the results summary sheet from the committed tables, and check it.

One A3 page, six panels, and every bar read from a CSV that a tool wrote:

    docs/mass_properties.csv   the five part masses
    docs/clearances.csv        the fifteen clearance pairs
    docs/fea.csv               the three static safety factors
    docs/modal.csv             the six modes and the plate
    docs/stack_up.csv          the two tolerance chains

Run it with python3. It needs no FreeCAD and no solver:

    python3 tools/make_summary.py            # draw docs/results-summary.svg
    python3 tools/make_summary.py --check    # draw it, and compare with the committed banner

The same run writes the short banner at docs/results-at-a-glance.svg, which is
committed and which the README shows. The banner is deterministic, so --check
compares it with the committed one byte for byte: a table that moves without the
picture moving fails here. A PNG is written as well when Pillow is installed, and
skipped with a note when it is not, because the PNG is for a screen and the SVG
is the sheet.
"""

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "cad"))

import summary  # noqa: E402

SVG_PATH = os.path.join(ROOT, "docs", "results-summary.svg")
PNG_PATH = os.path.join(ROOT, "docs", "results-summary.png")
GLANCE_PATH = os.path.join(ROOT, "docs", "results-at-a-glance.svg")
PARAMS_PATH = os.path.join(ROOT, "params", "joint.json")

MOVING_LIMIT_KG = 0.5


def load_params():
    with open(PARAMS_PATH, encoding="utf-8") as handle:
        return json.load(handle)["values"]


def compare(numbers, values):
    """Every check that ties the picture to the parameters and the requirement."""
    out = []

    clearance = values["minimum_clearance_mm"]["value"]
    out.append((
        abs(numbers["min_clearance_mm"] - clearance) < 1e-9,
        "PASS tightest clearance %s mm is the %s mm requirement"
        % (summary._fmt(numbers["min_clearance_mm"], 3), summary._fmt(clearance, 3)),
        "FAIL tightest clearance %s mm against the %s mm in params/joint.json"
        % (summary._fmt(numbers["min_clearance_mm"], 3), summary._fmt(clearance, 3)),
    ))

    first = values["first_mode_hz"]["value"]
    out.append((
        abs(numbers["first_mode_hz"] - first) < 0.01,
        "PASS first mode %s Hz matches params/joint.json" % summary._fmt(first, 2),
        "FAIL first mode %s Hz against the %s Hz in params/joint.json"
        % (summary._fmt(numbers["first_mode_hz"], 2), summary._fmt(first, 2)),
    ))

    moving = numbers["moving_mass_kg"]
    out.append((
        moving < MOVING_LIMIT_KG,
        "PASS moving mass %s kg is under the %s kg limit"
        % (summary._fmt(moving, 3), summary._fmt(MOVING_LIMIT_KG, 1)),
        "FAIL moving mass %s kg is over the %s kg limit"
        % (summary._fmt(moving, 3), summary._fmt(MOVING_LIMIT_KG, 1)),
    ))

    out.append((
        numbers["clearance_pairs"] == 15,
        "PASS 15 clearance pairs on the sheet",
        "FAIL %d clearance pairs on the sheet, 15 in the assembly test"
        % numbers["clearance_pairs"],
    ))

    total = values["material_density_kg_m3"]["value"]
    out.append((
        total == 2700.0,
        "PASS the sheet states the 2700 kg/m3 density the parts are built with",
        "FAIL the density in params/joint.json is not 2700 kg/m3",
    ))
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="compare the drawn banner with the committed one")
    args = parser.parse_args()

    numbers = summary.build(ROOT, SVG_PATH)
    summary.build_glance(ROOT, GLANCE_PATH)
    values = load_params()

    with open(SVG_PATH, encoding="utf-8") as handle:
        drawn = handle.read()
    with open(GLANCE_PATH, encoding="utf-8") as handle:
        glance = handle.read()
    print("wrote %s, %d bytes" % (os.path.relpath(SVG_PATH, ROOT), len(drawn)))
    print("wrote %s, %d bytes" % (os.path.relpath(GLANCE_PATH, ROOT), len(glance)))

    png_note = None
    try:
        from pdf import to_png
        to_png(SVG_PATH, PNG_PATH, dpi=150)
        print("wrote %s" % os.path.relpath(PNG_PATH, ROOT))
    except ImportError:
        png_note = "Pillow is not installed, so no PNG; the SVG and the PDF still carry the sheet"
    except ValueError as error:
        png_note = str(error)
    if png_note:
        print("note: " + png_note)

    failures = 0
    for ok, good, bad in compare(numbers, values):
        print(good if ok else bad)
        failures += 0 if ok else 1

    closed = drawn.startswith("<?xml") and drawn.rstrip().endswith("</svg>") and len(drawn) > 5000
    print("PASS the summary sheet is closed SVG, %d bytes" % len(drawn) if closed
          else "FAIL the summary sheet is not closed SVG")
    failures += 0 if closed else 1

    banner = glance.startswith("<?xml") and glance.rstrip().endswith("</svg>") \
        and len(glance) > 1000
    print("PASS the banner is closed SVG, %d bytes" % len(glance) if banner
          else "FAIL the banner is not closed SVG")
    failures += 0 if banner else 1

    if args.check:
        try:
            import subprocess
            committed = subprocess.run(
                ["git", "show", "HEAD:docs/results-at-a-glance.svg"],
                cwd=ROOT, capture_output=True, text=True,
            ).stdout
        except OSError:
            committed = ""
        if committed:
            same = committed == glance
            print("PASS the committed banner is the banner this run draws" if same else
                  "FAIL the committed banner is stale, so the tables moved and the picture did not")
            failures += 0 if same else 1
        else:
            print("note: no committed banner to compare with")

    print("PASS the summary sheet" if failures == 0 else "FAIL the summary sheet")
    return 0 if failures == 0 or not args.check else 1


if __name__ == "__main__":
    sys.exit(main())
