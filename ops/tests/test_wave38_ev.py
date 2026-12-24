import unittest
from ops.wave38_ev import expected_return,research_report
class EVTests(unittest.TestCase):
    def test_settlement(self):
        for i,v in enumerate((-1,-.5,0,.4,.8)):
            p=[0]*5;p[i]=1
            self.assertAlmostEqual(expected_return(p,1.8),v)
    def test_mixed(self):
        self.assertAlmostEqual(expected_return((.2,.2,.2,.2,.2),2),0)
        self.assertAlmostEqual(expected_return((.4,0,0,0,.6),2),.2)
    def test_invalid(self):
        for p,o in [((0,0,0,0,.9),2),((0,0,0,0,1),1),((0,0,0,0,1),float("inf")),((0,0,0,0,float("nan")),2)]:
            with self.assertRaises(ValueError): expected_return(p,o)
    def test_hold(self):
        self.assertEqual(research_report((0,0,1,0,0),2)["production_gate"],"HOLD")
