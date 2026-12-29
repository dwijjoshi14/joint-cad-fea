"""Stage 5 tests: the stack up reproduces, and the two chains keep their numbers.

The tool is the only thing that computes these numbers, so the test runs it the
same way a reader does and then reads the table it wrote.
"""

import csv
import json
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(ROOT, "tools", "stack_up.py")
CSV_PATH = os.path.join(ROOT, "docs", "stack_up.csv")
PARAMS = os.path.join(ROOT, "params", "joint.json")

CLEARANCE = "clearance_at_foot_hole"
ANGLE = "angle_at_handle"


def table():
    with open(CSV_PATH, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def result(chain, case, name):
    for row in table():
        if (
            row["kind"] == "result"
            and row["chain"] == chain
            and row["case"] == case
            and row["contributor"] == name
        ):
            return row
    raise AssertionError("%s %s %s is not in docs/stack_up.csv" % (chain, case, name))


class TestStackUpRuns(unittest.TestCase):
    def test_check_matches_the_committed_table(self):
        run = subprocess.run(
            [sys.executable, TOOL, "--check"], capture_output=True, text=True, cwd=ROOT
        )
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn("PASS", run.stdout)

    def test_both_chains_and_every_case_are_in_the_table(self):
        cases = {(row["chain"], row["case"]) for row in table() if row["kind"] == "result"}
        for case in ("as_drawn", "fixed_with_m3", "doweled_and_opened"):
            self.assertIn((CLEARANCE, case), cases)
        for case in ("as_drawn", "sensor_on_axis_12_bit", "sensor_on_axis_14_bit"):
            self.assertIn((ANGLE, case), cases)


class TestClearanceChain(unittest.TestCase):
    def test_as_drawn_holds_with_no_margin(self):
        row = result(CLEARANCE, "as_drawn", "worst case minimum gap")
        self.assertAlmostEqual(float(row["value"]), 0.2, delta=1e-6)
        self.assertEqual(row["verdict"], "holds")

    def test_fixing_the_foot_breaks_the_clearance(self):
        row = result(CLEARANCE, "fixed_with_m3", "worst case minimum gap")
        self.assertEqual(row["verdict"], "does not hold")
        self.assertLess(float(row["value"]), 0.0)

    def test_dowels_and_a_bigger_hole_hold(self):
        row = result(CLEARANCE, "doweled_and_opened", "worst case minimum gap")
        self.assertEqual(row["verdict"], "holds")
        self.assertGreater(float(row["value"]), 0.2)


class TestAngleChain(unittest.TestCase):
    def test_the_drawn_sensor_is_not_on_the_axis(self):
        row = result(ANGLE, "as_drawn", "sensor offset from the joint axis")
        self.assertAlmostEqual(float(row["value"]), 18.5, delta=1e-6)
        self.assertEqual(row["verdict"], "does not hold")

    def test_the_twelve_bit_sensor_is_over_the_budget(self):
        row = result(ANGLE, "sensor_on_axis_12_bit", "worst case angle error")
        self.assertAlmostEqual(float(row["value"]), 0.0509, delta=0.0005)
        self.assertEqual(row["verdict"], "does not hold")

    def test_the_fourteen_bit_sensor_holds(self):
        row = result(ANGLE, "sensor_on_axis_14_bit", "worst case angle error")
        self.assertEqual(row["verdict"], "holds")

    def test_the_shaft_twist_is_reported_and_not_counted(self):
        row = result(ANGLE, "sensor_on_axis_12_bit", "shaft twist at rated torque, reported not counted")
        self.assertEqual(row["verdict"], "not counted")
        self.assertGreater(float(row["value"]), 0.05)


class TestParameters(unittest.TestCase):
    def setUp(self):
        with open(PARAMS, encoding="utf-8") as handle:
            self.values = json.load(handle)["values"]

    def test_the_iso_bands_are_the_ones_the_tool_reads(self):
        self.assertEqual(self.values["shaft_diameter_6_h6_min_mm"]["value"], 5.992)
        self.assertEqual(self.values["shaft_diameter_6_h6_max_mm"]["value"], 6.0)
        self.assertEqual(self.values["foot_hole_6_4_h8_min_mm"]["value"], 6.4)
        self.assertEqual(self.values["foot_hole_6_4_h8_max_mm"]["value"], 6.422)

    def test_the_requirements_are_the_ones_in_the_docs(self):
        self.assertEqual(self.values["minimum_clearance_mm"]["value"], 0.2)
        self.assertEqual(self.values["encoder_noise_deg"]["value"], 0.05)


if __name__ == "__main__":
    unittest.main()
