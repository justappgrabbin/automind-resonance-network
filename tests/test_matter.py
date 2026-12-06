import json
import tempfile
import unittest

import numpy as np

from automind.resonance import matter
from automind.resonance.matter_search import MatterSearch, read_issue


class MatterPortTests(unittest.TestCase):
    def test_forces_match_energy(self):
        sheet = matter.Sheet(24)
        c = matter.Conditions(lam=10, field=3, field_direction=4).clean()
        rng = np.random.default_rng(1)
        X = sheet.initial(c, rng) + rng.normal(0, .08, (sheet.N, 3))
        F = sheet.forces(X, c)[0]
        for k in rng.integers(0, sheet.N * 3, 25):
            a, b = divmod(int(k), 3)
            X[a, b] += 1e-5; e1 = sheet.forces(X, c)[1]
            X[a, b] -= 2e-5; e2 = sheet.forces(X, c)[1]
            X[a, b] += 1e-5
            self.assertAlmostEqual(-(e1 - e2) / 2e-5, F[a, b], places=4)

    def test_original_model_keeps_checker_order(self):
        r = matter.simulate({"steps": 800})
        self.assertGreater(r["checker_order"], 0.95)
        self.assertEqual(sum(r["occupancy"][2:12]), 0)  # only original up (1) / down (12)

    def test_strong_wells_use_all_twelve_directions(self):
        r = matter.simulate({"steps": 800, "lam": 500, "start": "random", "kT": 0.3})
        self.assertGreater(r["direction_diversity"], 0.9)


class MatterSearchTests(unittest.TestCase):
    def test_unreadable_issue_is_not_searched(self):
        r = MatterSearch("blue banana", tempfile.mkdtemp()).run(2)
        self.assertFalse(r["understood"])

    def test_search_finds_conditions_for_issue(self):
        r = MatterSearch("I feel stuck and need to explore options", tempfile.mkdtemp()).run(5)
        json.dumps(r)
        self.assertTrue(r["understood"])
        self.assertEqual(r["steps"], 5)
        self.assertGreater(r["best_quality"], 0.9)
        self.assertEqual(read_issue("explore")["targets"], {"direction_diversity": 1.0})


if __name__ == "__main__":
    unittest.main()
