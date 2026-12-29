"""Stage 1 tests: the parts rebuild, the STEP files are real, the parameters agree.

The mass and interface test runs the same command a reader runs, so a part that
changes without the committed table changing fails here.
"""

import json
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(ROOT, "tools", "export_step.py")
PARAMS = os.path.join(ROOT, "params", "joint.json")
STEP_DIR = os.path.join(ROOT, "cad", "step")

PARTS = ["mount_plate", "bearing_housing", "shaft", "handle", "encoder_bracket"]


class TestRebuild(unittest.TestCase):
    def test_rebuild_matches_committed_table(self):
        result = subprocess.run(
            [sys.executable, TOOL, "--check"],
            capture_output=True,
            text=True,
            cwd=ROOT,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("PASS", result.stdout)

    def test_step_files_are_step(self):
        if not os.path.exists(STEP_DIR):
            subprocess.run([sys.executable, TOOL], check=True, capture_output=True, cwd=ROOT)
        for name in PARTS:
            path = os.path.join(STEP_DIR, name + ".step")
            self.assertTrue(os.path.exists(path), path)
            with open(path, encoding="utf-8", errors="replace") as handle:
                head = handle.readline().strip()
            self.assertEqual(head, "ISO-10303-21;", path)


class TestParameters(unittest.TestCase):
    def setUp(self):
        with open(PARAMS, encoding="utf-8") as handle:
            self.values = json.load(handle)["values"]

    def test_control_model_numbers_are_copied_not_retyped(self):
        self.assertEqual(self.values["coupling_stiffness_nm_per_rad"]["value"], 250.0)
        self.assertEqual(self.values["hand_inertia_kg_m2"]["value"], 0.00015)
        self.assertEqual(self.values["anti_resonance_hz"]["value"], 205.0)
        self.assertEqual(self.values["position_loop_hz"]["value"], 0.81)

    def test_interfaces_match_the_requirements(self):
        self.assertEqual(self.values["motor_pilot_diameter_mm"]["value"], 22.0)
        self.assertEqual(self.values["motor_hole_circle_mm"]["value"], 32.0)
        self.assertEqual(self.values["coupling_shaft_diameter_mm"]["value"], 6.0)
        self.assertEqual(self.values["clamp_face_distance_mm"]["value"], 40.0)
        self.assertEqual(self.values["handle_knob_diameter_mm"]["value"], 30.0)

    def test_every_value_names_its_source(self):
        for key, entry in self.values.items():
            self.assertIn("kind", entry, key)
            self.assertIn("source", entry, key)
            self.assertIn(
                entry["kind"],
                ("datasheet", "measured", "derived", "assumed", "requirement"),
                key,
            )


if __name__ == "__main__":
    unittest.main()
