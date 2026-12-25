import unittest
from ops.wave39_stress import stress
class StressTests(unittest.TestCase):
    def test_scenarios(self):
        r=stress([(0.4,0,0,0,0.6),(0.45,0,0,0,0.55)],2)
        self.assertEqual(r["scenario_count"],32)
        self.assertAlmostEqual(r["max_ev"],.2)
        self.assertAlmostEqual(r["min_ev"],-.0595)
        self.assertAlmostEqual(r["model_total_variation"],.05)
        self.assertEqual(r["production_gate"],"HOLD")
    def test_invalid(self):
        with self.assertRaises(ValueError): stress([(0,0,0,0,1)],2)
        with self.assertRaises(ValueError): stress([(0,0,0,0,1)]*2,1)
