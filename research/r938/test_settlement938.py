import unittest
from settlement938 import split, net_return, expected_net
class Tests(unittest.TestCase):
    def test_split(self):
        self.assertEqual(split(-1.25), ((-1.5,.5),(-1.0,.5)))
        self.assertEqual(split(2.75), ((2.5,.5),(3.0,.5)))
    def test_handicap(self):
        self.assertAlmostEqual(net_return('AH','home',-1.25,1.9,2,1),-.5)
        self.assertAlmostEqual(net_return('AH','home',-1.75,1.9,2,0),.45)
        self.assertAlmostEqual(net_return('AH','away',-1.75,1.9,2,0),-.45)
        self.assertAlmostEqual(net_return('AH','home',-1,1.9,1,0),0)
    def test_totals(self):
        self.assertAlmostEqual(net_return('OU','over',2.75,2,2,1),.5)
        self.assertAlmostEqual(net_return('OU','under',2.75,2,2,1),-.5)
        self.assertAlmostEqual(net_return('OU','under',3,2,2,1),0)
    def test_ev(self):
        p={(2,1):.5,(0,0):.5}
        self.assertAlmostEqual(expected_net('OU','over',2.75,2,p),-.25)
    def test_fail_closed(self):
        for bad in ({}, {(1,0):.7}):
            with self.assertRaises(ValueError): expected_net('OU','over',2.5,1.9,bad)
        with self.assertRaises(ValueError): net_return('AH','home',-.3,1.9,1,0)
if __name__=='__main__': unittest.main()
