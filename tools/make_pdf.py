#!/usr/bin/env python3
"""Stage 6: turn the sheets into one PDF drawing set, one A3 page per sheet.

The six part sheets are drawn by tools/make_drawing.py and the summary page by
tools/make_summary.py, all as SVG. This script reads that SVG back and writes
docs/joint-drawing-set.pdf: seven A3 landscape pages, vector strokes, at 1:1, so
a reader with no CAD licence and no FreeCAD can open and print the set.

Run it with python3. It needs no FreeCAD and no third party package:

    python3 tools/make_summary.py     # the summary page, from the CSV tables
    python3 tools/make_drawing.py     # the six part sheets, from the solids
    python3 tools/make_pdf.py         # seven pages into docs/joint-drawing-set.pdf
    python3 tools/make_pdf.py --check # write it, then check the page count and the paper

The PDF is committed, so a reader with no CAD licence, no FreeCAD and no Python
can open it. The sheets are its source: when a sheet moves, run this command
again and commit the new PDF. The tests fail when the committed PDF is not the
file this command builds. CI builds the PDF, compares it with the commit and
uploads it with the package. The check fails if a page is not A3 landscape or if
a page came out empty.
"""

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "cad"))

import pdf  # noqa: E402

SHEET_DIR = os.path.join(ROOT, "docs", "drawing")
SUMMARY_PATH = os.path.join(ROOT, "docs", "results-summary.svg")
PDF_PATH = os.path.join(ROOT, "docs", "joint-drawing-set.pdf")

SHEETS = (
    "JC-100_assembly.svg",
    "JC-101_mount_plate.svg",
    "JC-102_bearing_housing.svg",
    "JC-103_shaft.svg",
    "JC-104_handle.svg",
    "JC-105_encoder_bracket.svg",
)

MIN_PAGE_BYTES = 4000


def inputs():
    paths = [os.path.join(SHEET_DIR, name) for name in SHEETS]
    paths.append(SUMMARY_PATH)
    missing = [path for path in paths if not os.path.exists(path)]
    if missing:
        for path in missing:
            print("missing %s" % os.path.relpath(path, ROOT))
        raise SystemExit("run tools/make_drawing.py and tools/make_summary.py first")
    return paths


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="check the page count, the paper and every page")
    args = parser.parse_args()

    paths = inputs()
    pdf.write_pdf(paths, PDF_PATH)
    size = os.path.getsize(PDF_PATH)
    print("wrote %s, %d bytes, %d pages"
          % (os.path.relpath(PDF_PATH, ROOT), size, len(paths)))

    with open(PDF_PATH, "rb") as handle:
        data = handle.read()
    failures = 0
    for path in paths:
        ops = pdf.read_ops(path)
        page = pdf.page_content(ops)
        ok = len(page) > MIN_PAGE_BYTES
        print("PASS %s, %d drawing ops" % (os.path.basename(path), len(ops)) if ok
              else "FAIL %s drew only %d bytes" % (os.path.basename(path), len(page)))
        failures += 0 if ok else 1

    count = data.count(b"/Type /Page /Parent")
    ok = count == len(paths)
    print("PASS %d A3 pages" % count if ok else "FAIL %d pages against %d sheets"
          % (count, len(paths)))
    failures += 0 if ok else 1

    box = b"/MediaBox [0 0 %.4f %.4f]" % (pdf.PAGE_W_PT, pdf.PAGE_H_PT)
    ok = data.count(box) == count
    print("PASS every page is 420 by 297 mm landscape" if ok
          else "FAIL a page does not carry the A3 media box")
    failures += 0 if ok else 1

    ok = data.startswith(b"%PDF-1.4") and data.rstrip().endswith(b"%%EOF")
    print("PASS the PDF header and trailer are closed" if ok
          else "FAIL the PDF header or trailer is wrong")
    failures += 0 if ok else 1

    print("PASS the drawing set" if failures == 0 else "FAIL the drawing set")
    return 0 if failures == 0 or not args.check else 1


if __name__ == "__main__":
    sys.exit(main())
