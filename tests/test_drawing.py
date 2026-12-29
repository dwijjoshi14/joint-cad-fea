"""Stage 5 tests: the sheets rebuild, the table matches, and the fits agree.

The drawing test runs the same command a reader runs, so a part that changes
without its sheet and its committed table changing fails here.
"""

import csv
import json
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(ROOT, "tools", "make_drawing.py")
PARAMS = os.path.join(ROOT, "params", "joint.json")
CSV_PATH = os.path.join(ROOT, "docs", "dimensions.csv")
OUT_DIR = os.path.join(ROOT, "docs", "drawing")

SHEETS = (
    "JC-100_assembly.svg",
    "JC-101_mount_plate.svg",
    "JC-102_bearing_housing.svg",
    "JC-103_shaft.svg",
    "JC-104_handle.svg",
    "JC-105_encoder_bracket.svg",
)


class TestDrawing(unittest.TestCase):
    def test_check_passes(self):
        result = subprocess.run(
            [sys.executable, TOOL, "--check"],
            capture_output=True,
            text=True,
            cwd=ROOT,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("PASS", result.stdout)

    def test_sheets_are_closed_svg(self):
        for name in SHEETS:
            path = os.path.join(OUT_DIR, name)
            self.assertTrue(os.path.exists(path), path)
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
            self.assertTrue(text.startswith("<?xml"), name)
            self.assertIn("</svg>", text[-20:], name)
            self.assertGreater(len(text), 5000, name)


class TestDimensionTable(unittest.TestCase):
    def setUp(self):
        with open(CSV_PATH, newline="", encoding="utf-8") as handle:
            self.rows = list(csv.DictReader(handle))
        with open(PARAMS, encoding="utf-8") as handle:
            self.values = json.load(handle)["values"]

    def test_every_row_has_a_number_and_a_sheet(self):
        self.assertGreater(len(self.rows), 60)
        for row in self.rows:
            self.assertIn(row["sheet"], ("JC-100", "JC-101", "JC-102", "JC-103",
                                         "JC-104", "JC-105"), row)
            float(row["nominal"])

    def test_five_fits_are_on_the_sheets(self):
        fits = {
            ("mount_plate", "pilot_dia"): "H7",
            ("bearing_housing", "bore_dia"): "H7",
            ("handle", "bore_dia"): "H7",
            ("shaft", "shaft_dia"): "h6",
            ("encoder_bracket", "foot_hole_dia"): "H8",
        }
        for (part, feature), mark in fits.items():
            row = next(
                (item for item in self.rows
                 if item["part"] == part and item["feature"] == feature),
                None,
            )
            self.assertIsNotNone(row, (part, feature))
            self.assertIn(mark, row["tolerance"], (part, feature))

    def test_fit_bands_match_the_params(self):
        pilot = self.values["pilot_bore_22_h7_max_mm"]["value"] - 22.0
        self.assertAlmostEqual(pilot, 0.021, places=3)
        foot = self.values["foot_hole_6_4_h8_max_mm"]["value"] - 6.4
        self.assertAlmostEqual(foot, 0.022, places=3)
        shaft = self.values["shaft_diameter_6_h6_min_mm"]["value"] - 6.0
        self.assertAlmostEqual(shaft, -0.008, places=3)

    def test_the_clearance_result_is_on_the_assembly_sheet(self):
        row = next(
            (item for item in self.rows
             if item["part"] == "assembly" and item["feature"] == "gap_min"),
            None,
        )
        self.assertIsNotNone(row)
        self.assertAlmostEqual(float(row["nominal"]), 0.2, places=6)


if __name__ == "__main__":
    unittest.main()
