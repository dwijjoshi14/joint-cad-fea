#!/usr/bin/env python3
"""Stage 6: put the released artefacts in one zip a reader can download.

The package holds the report, the drawing set as PDF and as six SVG sheets, the
summary page, every table, and the scripts that wrote them. It is built from an
explicit list of files, so a file that a document names and that does not exist
stops the package instead of going out missing. The PNG of the summary page is a
bonus: it is added when Pillow is on the path, and skipped when it is not.

    python3 tools/package.py            # write docs/joint-cad-fea-2026-12-14.zip
    python3 tools/package.py --check    # build it, then check every member is in it

The zip is build output and it is not committed: git already carries every file
in it. CI writes the same zip and uploads it, so a reader can download one file.
The zip is deterministic, so two builds of the same tree are the same bytes.
"""

import argparse
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RELEASE_DATE = "2026-12-14"
ZIP_PATH = os.path.join(ROOT, "docs", "joint-cad-fea-%s.zip" % RELEASE_DATE)

FIXED_TIME = (2026, 12, 14, 0, 0, 0)

REQUIRED = (
    "README.md",
    "params/joint.json",
    "docs/report.md",
    "docs/portfolio.md",
    "docs/plan.md",
    "docs/results.md",
    "docs/requirements.md",
    "docs/assembly.md",
    "docs/static_fea.md",
    "docs/modal_fea.md",
    "docs/gdt.md",
    "docs/tolerance_stack_up.md",
    "docs/joint-drawing-set.pdf",
    "docs/results-summary.svg",
    "docs/results-at-a-glance.svg",
    "docs/mass_properties.csv",
    "docs/bom.csv",
    "docs/clearances.csv",
    "docs/fea.csv",
    "docs/modal.csv",
    "docs/dimensions.csv",
    "docs/stack_up.csv",
    "docs/drawing/JC-100_assembly.svg",
    "docs/drawing/JC-101_mount_plate.svg",
    "docs/drawing/JC-102_bearing_housing.svg",
    "docs/drawing/JC-103_shaft.svg",
    "docs/drawing/JC-104_handle.svg",
    "docs/drawing/JC-105_encoder_bracket.svg",
)

CODE_DIRS = ("cad", "fea", "tools", "tests")

# The PNG needs Pillow, which is not on the path in CI, so it is a bonus file.
OPTIONAL = ("docs/results-summary.png",)


def code_files():
    out = []
    for folder in CODE_DIRS:
        base = os.path.join(ROOT, folder)
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            if name.endswith(".py"):
                out.append("%s/%s" % (folder, name))
    return out


def members():
    here = [name for name in OPTIONAL if os.path.exists(os.path.join(ROOT, name))]
    return sorted(set(REQUIRED) | set(here) | set(code_files()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="check every file is present and in the zip")
    args = parser.parse_args()

    names = members()
    missing = [name for name in REQUIRED if not os.path.exists(os.path.join(ROOT, name))]
    for name in missing:
        print("missing %s" % name)
    if missing:
        print("%d files missing, so no package" % len(missing))
        return 1
    print("PASS %d files are present" % len(names))

    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in names:
            info = zipfile.ZipInfo(name, date_time=FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            with open(os.path.join(ROOT, name), "rb") as handle:
                archive.writestr(info, handle.read())
    size = os.path.getsize(ZIP_PATH)
    print("wrote %s, %d bytes, %d members"
          % (os.path.relpath(ZIP_PATH, ROOT), size, len(names)))

    failures = 0
    with zipfile.ZipFile(ZIP_PATH) as archive:
        inside = set(archive.namelist())
        bad = archive.testzip()
    ok = bad is None
    print("PASS every member reads back" if ok else "FAIL member %s is corrupt" % bad)
    failures += 0 if ok else 1

    ok = inside == set(names)
    print("PASS the zip holds every file on the list" if ok
          else "FAIL the zip differs from the list by %d names" % len(inside ^ set(names)))
    failures += 0 if ok else 1

    ok = "docs/joint-drawing-set.pdf" in inside
    print("PASS the drawing set PDF is in the package" if ok
          else "FAIL the drawing set PDF is not in the package")
    failures += 0 if ok else 1

    print("PASS the package" if failures == 0 else "FAIL the package")
    return 0 if failures == 0 or not args.check else 1


if __name__ == "__main__":
    sys.exit(main())
