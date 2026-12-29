"""Stage 2 tests: the assembly closes, the clearances hold, the inertia is recorded.

The heavy test runs the same command a reader runs, so a part that moves in the
assembly without the committed tables changing fails the build.
"""

import csv
import json
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(ROOT, "tools", "export_assembly.py")
PARAMS = os.path.join(ROOT, "params", "joint.json")
BOM = os.path.join(ROOT, "docs", "bom.csv")
CLEARANCES = os.path.join(ROOT, "docs", "clearances.csv")

MACHINED = ["mount_plate", "bearing_housing", "shaft", "handle", "encoder_bracket"]


class TestAssembly(unittest.TestCase):
    def test_assembly_matches_the_committed_tables(self):
        result = subprocess.run(
            [sys.executable, TOOL, "--check"],
            capture_output=True,
            text=True,
            cwd=ROOT,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("PASS", result.stdout)

    def test_every_clearance_pair_holds_twenty_hundredths(self):
        with open(CLEARANCES, newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertTrue(rows)
        pairs = [row for row in rows if row["kind"] == "clearance"]
        self.assertGreaterEqual(len(pairs), 10)
        for row in pairs:
            self.assertGreaterEqual(
                float(row["value_mm"]), 0.2 - 1e-9, "%s to %s" % (row["a"], row["b"])
            )

    def test_every_mate_closes(self):
        with open(CLEARANCES, newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        contacts = [row for row in rows if row["kind"] == "contact"]
        self.assertGreaterEqual(len(contacts), 5)
        for row in contacts:
            self.assertLess(abs(float(row["value_mm"])), 0.001, "%s to %s" % (row["a"], row["b"]))


class TestBillOfMaterials(unittest.TestCase):
    def setUp(self):
        with open(BOM, newline="", encoding="utf-8") as handle:
            self.rows = list(csv.DictReader(handle))
        with open(PARAMS, encoding="utf-8") as handle:
            self.values = json.load(handle)["values"]

    def test_every_machined_part_is_listed_once(self):
        machined = [row["item"] for row in self.rows if row["kind"] == "machined"]
        self.assertEqual(sorted(machined), sorted(MACHINED))

    def test_the_hardware_the_assembly_needs_is_listed(self):
        items = {row["item"]: int(row["qty"]) for row in self.rows}
        self.assertEqual(items["bearing"], 2)
        self.assertEqual(items["standoff"], 4)
        self.assertEqual(items["coupling"], 1)
        self.assertEqual(items["encoder"], 1)
        self.assertEqual(items["motor"], 1)

    def test_machined_mass_matches_the_part_table(self):
        total = sum(
            float(row["mass_kg"]) for row in self.rows if row["kind"] == "machined"
        )
        self.assertAlmostEqual(total, 0.521323, places=5)

    def test_recorded_inertia_has_a_source(self):
        for key in ("handle_inertia_measured_kg_m2", "moving_inertia_kg_m2"):
            self.assertIn(key, self.values)
            self.assertIn("kind", self.values[key])
            self.assertIn("source", self.values[key])


class TestInertiaAgainstTheModel(unittest.TestCase):
    def setUp(self):
        with open(PARAMS, encoding="utf-8") as handle:
            self.values = json.load(handle)["values"]

    def test_the_drawn_handle_is_reported_against_the_model_assumption(self):
        assumed = self.values["hand_inertia_kg_m2"]["value"]
        measured = self.values["handle_inertia_measured_kg_m2"]["value"]
        moving = self.values["moving_inertia_kg_m2"]["value"]
        self.assertEqual(assumed, 0.00015)
        self.assertGreater(measured, assumed)
        self.assertAlmostEqual(moving, measured + self.values["shaft_inertia_kg_m2"]["value"], places=9)


if __name__ == "__main__":
    unittest.main()
