import unittest
from ops.wave30_holdout_score import score,require_release
class ScoreTests(unittest.TestCase):
    def test_metrics(self):
        r=(("2021-08-01","en.1","A","B"),0,(.8,.1,.1),(.6,.2,.2),(.4,.3,.3))
        m=score([r],1)
        self.assertAlmostEqual(m["metrics"]["fusion"]["log_loss"],-__import__("math").log(.62))
        self.assertEqual(m["production_gate"],"HOLD")
        self.assertFalse(m["fusion_lower_log_loss"])
        with self.assertRaises(ValueError): score([r,r],2)
        with self.assertRaises(ValueError): score([r],2)
        with self.assertRaises(ValueError): score([(*r[:2],(float("nan"),0,1),*r[3:])],1)
    def test_gate(self):
        for a,b,c in [(False,True,True),(True,False,True),(True,True,False),(1,True,True)]:
            with self.assertRaises(RuntimeError):
                require_release(structural_verified=a,independent_source_verified=b,code_frozen=c)
        require_release(structural_verified=True,independent_source_verified=True,code_frozen=True)
