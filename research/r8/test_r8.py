import unittest
from r8 import evaluate,forward_splits
def row(i):
 t=10000+i*1000
 return dict(match_id=str(i),predicted_at=t-100,kickoff=t,settled_at=t+100,
             p_home=.5,p_draw=.25,p_away=.25,result="home")
class R8Tests(unittest.TestCase):
 def test_metrics(self):
  r=evaluate([row(i) for i in range(40)])
  self.assertEqual(r["n"],40)
  self.assertAlmostEqual(r["brier"],.125)
  self.assertAlmostEqual(r["log_loss"],.6931471805599453)
  self.assertEqual(r["production_gate"],"HOLD")
 def test_hold(self):
  self.assertEqual(evaluate([row(0)])["status"],"HOLD")
 def test_reject(self):
  for change in ({"predicted_at":10000},{"p_home":float("nan")},
                 {"result":"unknown"},{"p_home":.6}):
   x=row(0);x.update(change)
   with self.assertRaises(ValueError):evaluate([x])
  with self.assertRaises(ValueError):evaluate([row(0),row(0)])
 def test_splits(self):
  splits=list(forward_splits([row(i) for i in range(45)],30,10))
  self.assertEqual([(len(a),len(b)) for a,b in splits],[(30,10),(40,5)])
if __name__=="__main__":unittest.main()
