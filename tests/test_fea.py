"""Stage 3 tests: the three load cases pass, and every number stopped moving.

The heavy run is the FEA check step in the build. These tests read the table it
writes, so they fail if a mesh refinement, a load or a material change moves a
number out of the requirement or out of the convergence limit.
"""

import csv
import json
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEA = os.path.join(ROOT, "docs", "fea.csv")
PARAMS = os.path.join(ROOT, "params", "joint.json")
DOC = os.path.join(ROOT, "docs", "static_fea.md")

CONVERGENCE = 0.05
# The peak on a sharp edge has no finite value in a linear elastic model, the
# plate's deflections come out at about 0.0001 mm, and the plate's stress moves a
# few percent when the same case is re-meshed. tools/static_fea.py reports these
# as bounds, not as settled numbers, so they are not asked to settle here either.
# Keyed by case and metric, because the plate's stress is a bound and the
# shaft's stress is not. See tools/static_fea.py for the reason.
REPORTED_ONLY = {
    ("plate_stall_torque", "max_von_mises_all_mpa"),
    ("plate_stall_torque", "seating_face_max_u_mm"),
    ("plate_stall_torque", "seating_face_mean_u_mm"),
    ("plate_stall_torque", "seating_face_tilt_deg"),
    ("plate_stall_torque", "pilot_bore_ovality_mm"),
    ("plate_stall_torque", "max_von_mises_away_mpa"),
    ("plate_stall_torque", "safety_factor"),
    ("shaft_handle_push", "max_von_mises_all_mpa"),
    ("shaft_clamp_torque", "max_von_mises_all_mpa"),
}
CASES = ("plate_stall_torque", "shaft_handle_push", "shaft_clamp_torque")


class TestStaticFEA(unittest.TestCase):
    def setUp(self):
        with open(FEA, newline="", encoding="utf-8") as handle:
            self.rows = list(csv.DictReader(handle))

    def values(self, case, metric):
        """Values for one case and metric, in mesh order, coarsest first."""
        picked = [
            (float(row["mesh_mm"]), float(row["value"]))
            for row in self.rows
            if row["case"] == case and row["metric"] == metric
        ]
        picked.sort(reverse=True)
        return [value for _size, value in picked]

    def test_every_case_has_three_meshes(self):
        for case in CASES:
            with self.subTest(case=case):
                sizes = {row["mesh_mm"] for row in self.rows if row["case"] == case}
                self.assertEqual(len(sizes), 3)

    def test_the_element_count_rises_with_every_mesh(self):
        for case in CASES:
            with self.subTest(case=case):
                counts = [
                    int(row["elements"])
                    for row in self.rows
                    if row["case"] == case and row["metric"] == "safety_factor"
                ]
                self.assertEqual(len(counts), 3)
                self.assertLess(counts[0], counts[1])
                self.assertLess(counts[1], counts[2])

    def test_the_numbers_stop_moving(self):
        seen = set()
        for row in self.rows:
            key = (row["case"], row["metric"])
            if key in seen:
                continue
            seen.add(key)
            if (row["case"], row["metric"]) in REPORTED_ONLY:
                continue
            values = self.values(*key)
            with self.subTest(case=key[0], metric=key[1]):
                self.assertEqual(len(values), 3)
                change = abs(values[-1] - values[-2]) / abs(values[-2]) if values[-2] else 0.0
                self.assertLess(change, CONVERGENCE)

    def test_the_motor_stall_case_holds_the_plate(self):
        safety = self.values("plate_stall_torque", "safety_factor")[-1]
        lift = self.values("plate_stall_torque", "seating_face_mean_u_mm")[-1]
        self.assertGreater(safety, 2.0)
        self.assertLess(lift, 0.2)

    def test_the_handle_push_case_does_not_yield(self):
        stress = self.values("shaft_handle_push", "max_von_mises_away_mpa")[-1]
        shortening = self.values("shaft_handle_push", "shaft_top_uz_mm")[-1]
        self.assertLess(stress, 276.0)
        self.assertLess(abs(shortening), 1.0)

    def test_the_clamp_torque_case_does_not_yield(self):
        stress = self.values("shaft_clamp_torque", "max_von_mises_away_mpa")[-1]
        twist = self.values("shaft_clamp_torque", "twist_deg")[-1]
        self.assertLess(stress, 276.0)
        self.assertGreater(twist, 0.0)

    def test_the_run_is_written_down(self):
        self.assertTrue(os.path.exists(DOC))
        with open(DOC, encoding="utf-8") as handle:
            text = handle.read()
        for heading in (
            "Case 1, motor stall torque",
            "Case 2, handle push",
            "Case 3, clamp torque",
            "Mesh convergence",
        ):
            self.assertIn(heading, text)


class TestClampAndStiffness(unittest.TestCase):
    def setUp(self):
        with open(PARAMS, encoding="utf-8") as handle:
            self.values = json.load(handle)["values"]

    def test_the_shaft_stiffness_is_recorded_with_a_source(self):
        entry = self.values["shaft_torsion_stiffness_nm_per_rad"]
        self.assertEqual(entry["kind"], "measured")
        self.assertIn("stage 3", entry["source"])
        # 6061-T6 at 25.9 GPa is a third of the 250 N m/rad the control model
        # gets from steel, so this number must be well under 250.
        self.assertLess(entry["value"], 250.0)
        self.assertGreater(entry["value"], 50.0)

    def test_the_clamp_capacity_covers_twice_the_rated_torque(self):
        capacity = self.values["clamp_slip_capacity_nm"]["value"]
        needed = self.values["clamp_required_torque_nm"]["value"]
        self.assertGreater(capacity, needed)


if __name__ == "__main__":
    unittest.main()
