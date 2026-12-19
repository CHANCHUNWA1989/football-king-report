import unittest
from r7 import poisson_scores,audit_distribution
class R7Tests(unittest.TestCase):
 def test_mass(self):
  for a,b in [(0,0),(1.4,1.1),(3,2),(8,8)]:
   self.assertTrue(audit_distribution(poisson_scores(a,b)))
 def test_rejections(self):
  for a,b in [(-1,1),(float('nan'),1),(1,float('inf'))]:
   with self.assertRaises(ValueError):poisson_scores(a,b)
  self.assertFalse(audit_distribution([(0,0,.7),(0,0,.3)]))
  self.assertFalse(audit_distribution([(0,0,float('nan'))]))
  self.assertFalse(audit_distribution([(0,0,1)],(1,0)))
 def test_symmetry(self):
  x=poisson_scores(1.5,1.5,8)
  d={(h,a):p for h,a,p in x}
  for h,a,p in x:self.assertAlmostEqual(p,d[a,h])
if __name__=='__main__':unittest.main()
