import unittest
from r13 import replay
def row(i):
 t=1000+i*1000
 p=dict(match_id=str(i),kickoff=t,predicted_at=t-100,
        probabilities=[.5,.25,.25],sealed=True,production_recommendations="DISABLED")
 f=dict(match_id=str(i),kickoff=t,settled_at=t+100,
        score=[1,0],independent_verified=True,status="FT")
 return p,f
class R13Tests(unittest.TestCase):
 def test_empty(self):
  r=replay([],[])
  self.assertEqual(r["split_status"],"NO_MATCHED_ROWS")
  self.assertIsNone(r["roi"])
 def test_forward(self):
  ps,fs=zip(*(row(i) for i in range(45)))
  r=replay(list(ps),list(fs))
  self.assertEqual(r["matched"],45)
  self.assertEqual(r["forward_split_sizes"],[(30,10),(40,5)])
  self.assertEqual(r["split_status"],"PASS")
  self.assertEqual(r["production_gate"],"HOLD")
 def test_quarantine(self):
  p,f=row(1);f["independent_verified"]=False
  r=replay([p],[f])
  self.assertEqual(r["matched"],0)
 def test_no_real_odds(self):
  p,f=row(1);r=replay([p],[f])
  self.assertIsNone(r["ev"])
  self.assertIsNone(r["roi"])
if __name__=="__main__":unittest.main()
