import unittest
from r9 import pair_archives
def p(i="m",kickoff=200):
 return dict(match_id=i,kickoff=kickoff,predicted_at=100,probabilities=[.5,.3,.2],
             sealed=True,production_recommendations="DISABLED")
def f(i="m",kickoff=200):
 return dict(match_id=i,kickoff=kickoff,settled_at=300,score=[2,1],
             independent_verified=True,status="FT")
class R9Tests(unittest.TestCase):
 def test_join(self):
  x=pair_archives([p()],[f()])
  self.assertEqual(x["rows"][0]["result"],"home")
  self.assertEqual(x["production_gate"],"HOLD")
 def test_unverified(self):
  r=f();r["independent_verified"]=False
  x=pair_archives([p()],[r])
  self.assertEqual(x["rows"],[])
  self.assertEqual(x["quarantine"]["missing_independent_final"],1)
 def test_conflict(self):
  r=f();r2=f();r2["score"]=[0,3]
  self.assertEqual(pair_archives([p()],[r,r2])["rows"],[])
 def test_duplicate_and_future(self):
  x=pair_archives([p(),p()],[f()])
  self.assertEqual(len(x["rows"]),1)
  self.assertEqual(x["quarantine"]["duplicate_prediction"],1)
  future=p();future["predicted_at"]=201
  self.assertEqual(pair_archives([future],[f()])["rows"],[])
if __name__=="__main__":unittest.main()
