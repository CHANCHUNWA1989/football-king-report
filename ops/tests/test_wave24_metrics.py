import math
import unittest
from ops.wave24_metrics import evaluate

class MetricsTest(unittest.TestCase):
    def test_perfect(self):
        r=evaluate([((1,0,0),0),((0,1,0),1),((0,0,1),2)])
        for k in ("log_loss","brier","rps","pooled_ece"):
            self.assertAlmostEqual(r[k],0)
    def test_uniform(self):
        r=evaluate([((1/3,)*3,i) for i in range(3)])
        self.assertAlmostEqual(r["log_loss"],math.log(3))
        self.assertAlmostEqual(r["brier"],2/3)
        self.assertAlmostEqual(r["rps"],2/9)
        self.assertAlmostEqual(r["pooled_ece"],0)
    def test_wrong_extreme(self):
        r=evaluate([((1,0,0),2)])
        self.assertAlmostEqual(r["log_loss"],-math.log(1e-15))
        self.assertEqual(r["brier"],2)
        self.assertEqual(r["rps"],1)
    def test_invalid(self):
        for p,y in [((float("nan"),0,1),0),((.5,.5,.5),0),((1,0,0),True),((1,0,0),3),((-1,1,1),0)]:
            with self.assertRaises(ValueError):
                evaluate([(p,y)])
        with self.assertRaises(ValueError):
            evaluate([])
