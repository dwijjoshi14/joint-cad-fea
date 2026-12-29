"""Stage 4 tests: the first modes, the two separation rules, and the inertia.

The heavy run is the modal check step in the build. These tests read the table it
writes, so they fail if a mesh refinement, a support or a material change moves
the first mode out of a rule or out of the convergence limit.
"""

import csv
import json
import math
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABLE = os.path.join(ROOT, "docs", "modal.csv")
PARAMS = os.path.join(ROOT, "params", "joint.json")
DOC = os.path.join(ROOT, "docs", "modal_fea.md")

CONVERGENCE = 0.05
REPORTED = {"moving_assembly": 3, "frame_plate": 3}
SEPARATION = 0.20


class TestModalFEA(unittest.TestCase):
    def setUp(self):
        with open(TABLE, newline="", encoding="utf-8") as handle:
            self.rows = list(csv.DictReader(handle))
        with open(PARAMS, encoding="utf-8") as handle:
            self.values = json.load(handle)["values"]

    def frequencies(self, case, mode):
        """Frequencies for one mode, coarsest mesh first."""
        picked = [
            (float(row["mesh_mm"]), float(row["frequency_hz"]))
            for row in self.rows
            if row["case"] == case and int(row["mode"]) == mode
        ]
        picked.sort(reverse=True)
        return [value for _size, value in picked]

    def test_every_case_has_three_meshes(self):
        for case in REPORTED:
            with self.subTest(case=case):
                sizes = {row["mesh_mm"] for row in self.rows if row["case"] == case}
                self.assertEqual(len(sizes), 3)

    def test_the_element_count_rises_with_every_mesh(self):
        for case in REPORTED:
            with self.subTest(case=case):
                counts = [
                    int(row["elements"])
                    for row in self.rows
                    if row["case"] == case and int(row["mode"]) == 1
                ]
                self.assertEqual(len(counts), 3)
                self.assertLess(counts[0], counts[1])
                self.assertLess(counts[1], counts[2])

    def test_the_reported_modes_stop_moving(self):
        for case, modes in REPORTED.items():
            for mode in range(1, modes + 1):
                values = self.frequencies(case, mode)
                with self.subTest(case=case, mode=mode):
                    self.assertEqual(len(values), 3)
                    change = abs(values[-1] - values[-2]) / values[-2]
                    self.assertLess(change, CONVERGENCE)

    def test_the_first_mode_is_above_the_position_loop(self):
        loop = 10.0 * self.values["position_loop_hz"]["value"]
        first = self.frequencies("moving_assembly", 1)[-1]
        self.assertGreater(first, loop)
        self.assertGreater(first / loop, 5.0)

    def test_every_reported_mode_clears_the_anti_resonance(self):
        anti = self.values["anti_resonance_hz"]["value"]
        for case, modes in REPORTED.items():
            for mode in range(1, modes + 1):
                frequency = self.frequencies(case, mode)[-1]
                with self.subTest(case=case, mode=mode):
                    self.assertGreater(abs(frequency - anti) / anti, SEPARATION)

    def test_the_first_mode_matches_the_day_three_stiffness(self):
        stiffness = self.values["shaft_torsion_stiffness_nm_per_rad"]["value"]
        inertia = self.values["moving_inertia_kg_m2"]["value"]
        low = math.sqrt(stiffness / inertia) / (2.0 * math.pi)
        high = math.sqrt(stiffness * 35.0 / 25.0 / inertia) / (2.0 * math.pi)
        first = self.frequencies("moving_assembly", 1)[-1]
        self.assertGreater(first, 0.95 * low)
        self.assertLess(first, 1.02 * high)

    def test_the_first_mode_is_the_torsion_mode(self):
        row = [
            item
            for item in self.rows
            if item["case"] == "moving_assembly" and item["mode"] == "1"
        ][-1]
        self.assertEqual(row["kind"], "torsion")
        self.assertGreater(float(row["knob_percent"]), 90.0)
        self.assertGreater(float(row["hub_turn_percent"]), 50.0)

    def test_the_frame_is_stiffer_than_the_joint(self):
        plate = self.frequencies("frame_plate", 1)[-1]
        first = self.frequencies("moving_assembly", 1)[-1]
        self.assertGreater(plate, 20.0 * first)

    def test_the_run_is_written_down(self):
        self.assertTrue(os.path.exists(DOC))
        with open(DOC, encoding="utf-8") as handle:
            text = handle.read()
        for heading in (
            "The first three modes",
            "The first mode against the stage 3 stiffness",
            "Separation",
            "The inertia reading",
            "Mesh convergence",
        ):
            self.assertIn(heading, text)


class TestInertiaReading(unittest.TestCase):
    def setUp(self):
        with open(PARAMS, encoding="utf-8") as handle:
            self.values = json.load(handle)["values"]

    def test_the_first_mode_is_recorded_with_a_source(self):
        entry = self.values["first_mode_hz"]
        self.assertEqual(entry["kind"], "measured")
        self.assertIn("stage 4", entry["source"])
        # With the control model's 0.00015 kg m2 the same model sits near
        # 145 Hz, so the drawn mass has to put the recorded mode well under it.
        self.assertLess(entry["value"], 100.0)
        self.assertGreater(entry["value"], 50.0)

    def test_the_control_model_inertia_gives_a_higher_mode(self):
        drawn = self.values["moving_inertia_kg_m2"]["value"]
        assumed = self.values["hand_inertia_kg_m2"]["value"]
        expected = self.values["first_mode_hz"]["value"] * math.sqrt(drawn / assumed)
        recorded = self.values["first_mode_at_control_model_inertia_hz"]["value"]
        self.assertLess(abs(recorded - expected) / expected, 0.02)

    def test_the_recorded_mode_is_between_the_closed_form_limits(self):
        entry = self.values["first_mode_from_day3_stiffness_hz"]
        self.assertLess(entry["value"], self.values["first_mode_hz"]["value"])


if __name__ == "__main__":
    unittest.main()
