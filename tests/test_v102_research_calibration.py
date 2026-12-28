import unittest
from ops.v102_research_calibration import poisson_over25, research_ev, fit_temperature

class CalibrationTests(unittest.TestCase):
    def test_poisson(self):
        self.assertAlmostEqual(poisson_over25(2.5), 0.4561868841)
        self.assertEqual(poisson_over25(0), 0)
    def test_invalid(self):
        for x in [-1, float("nan"), float("inf")]:
            with self.assertRaises(ValueError):
                poisson_over25(x)
    def test_ev(self):
        self.assertAlmostEqual(research_ev(.6, 2)["theoretical_ev"], .2)
        self.assertEqual(research_ev(.6, 2, verified=True, calibrated=True)["production_gate"], "HOLD")
        self.assertFalse(research_ev(.6, 2)["evidence_ready"])
    def test_minimum(self):
        with self.assertRaises(ValueError):
            fit_temperature([(.7,1)]*99)
    def test_synthetic_fit(self):
        rows=[(.8,1)]*60+[(.8,0)]*40
        self.assertGreater(fit_temperature(rows), 1)

if __name__ == "__main__":
    unittest.main()
