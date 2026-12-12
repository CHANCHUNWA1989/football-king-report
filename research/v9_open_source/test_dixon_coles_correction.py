import unittest
from dixon_coles_correction import corrected_1x2


class DixonColesCorrectionTests(unittest.TestCase):
    def test_zero_rho(self):
        result = corrected_1x2(1.4, 1.1, 0)
        self.assertAlmostEqual(sum(result["probs"]), 1)
        self.assertFalse(result["rho_fitted"])

    def test_nonzero_rho(self):
        base = corrected_1x2(1.4, 1.1, 0)
        adjusted = corrected_1x2(1.4, 1.1, -0.1)
        self.assertNotAlmostEqual(base["probs"][1], adjusted["probs"][1])

    def test_reject_negative_mass(self):
        with self.assertRaises(ValueError):
            corrected_1x2(1.4, 1.1, 2)

    def test_reject_truncated_grid(self):
        with self.assertRaises(ValueError):
            corrected_1x2(2.4, 2.2, -0.1, max_goals=2)


if __name__ == "__main__":
    unittest.main()
