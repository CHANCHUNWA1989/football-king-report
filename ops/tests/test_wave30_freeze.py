import unittest
from ops.wave30_features26 import build as b26
from ops.wave30_features27 import build as b27
from ops.wave26_features import build as original26
from ops.wave27_features import build as original27

class FreezeTests(unittest.TestCase):
    def test_counterfactual(self):
        rows=[("2021-07-01","en.1","A","B",2,0),("2021-08-01","en.1","A","B",1,0),("2021-08-15","en.1","B","A",0,2),("2021-09-01","en.1","A","B",1,1)]
        altered=[r if r[0]<"2021-08-01" else (*r[:4],0,9) for r in rows]
        for build,original,n in [(b26,original26,19),(b27,original27,34)]:
            with self.subTest(n=n):
                self.assertEqual(build(rows),original(rows))
                a=build(rows,"2021-08-01")
                b=build(altered,"2021-08-01")
                self.assertEqual([(d,x) for d,x,y in a],[(d,x) for d,x,y in b])
                self.assertNotEqual([y for d,x,y in a],[y for d,x,y in b])
                self.assertTrue(all(len(x)==n for d,x,y in a))
                self.assertNotEqual([x for d,x,y in build(rows)],[x for d,x,y in build(altered)])
if __name__=="__main__":
    unittest.main()
