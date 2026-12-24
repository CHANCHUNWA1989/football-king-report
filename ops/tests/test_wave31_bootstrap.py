import unittest
from ops.wave31_paired_bootstrap import compare
class BootstrapTests(unittest.TestCase):
    def test_direction(self):
        rows=[(f"2021-08-{i:02}",0,(.8,.1,.1),(.4,.3,.3)) for i in range(1,11)]
        a=compare(rows,100)
        self.assertEqual(a,compare(rows,100))
        self.assertTrue(a["lower_loss_supported"])
        self.assertAlmostEqual(a["difference"],-__import__("math").log(2))
        self.assertFalse(compare([(d,y,q,p) for d,y,p,q in rows],100)["lower_loss_supported"])
        self.assertEqual(compare([(d,y,p,p) for d,y,p,q in rows],100)["ci95"],[0,0])
    def test_invalid(self):
        with self.assertRaises(ValueError): compare([],100)
        with self.assertRaises(ValueError): compare([("2021-08-01",0,(float("nan"),0,1),(.4,.3,.3))],100)
