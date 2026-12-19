import unittest
from r6 import grade, evaluate


class TestR6(unittest.TestCase):
    def setUp(self):
        common = dict(id='test', kickoff=100, revision='1', score=[1,0], reds=[0,0], minute=15)
        self.f = dict(common, competition='test', home='A', away='B', source='test',
                      observed=1000, status='LIVE')
        self.q = dict(common, source='HKJC', authorized=True, verified=True, market_id='m',
                      evidence_id='synthetic', basis='FULL_SCORE', status='OPEN',
                      quoted=1001, collected=1002, market='AH', line=-.75,
                      odds=dict(home=2,away=1.8))
        self.m = dict(common, version='toy', report='synthetic', created=1003,
                      calibrated=True, out_of_sample=True, final_scores=[[1,0,.6],[1,1,.4]])

    def test_grades(self):
        for n in range(-24,25):
            for x in range(8):
                for y in range(8):
                    self.assertEqual(grade('home',n/4,x,y),-grade('away',n/4,x,y))
                    self.assertEqual(grade('over',abs(n)/4,x,y),-grade('under',abs(n)/4,x,y))
        self.assertEqual([grade('home',i/4,0,0) for i in range(-2,3)],[-2,-1,0,1,2])

    def test_ev(self):
        r=evaluate(self.f,self.q,self.m,1010)
        self.assertAlmostEqual(r['ev']['home'],-.1)
        self.assertAlmostEqual(r['ev']['away'],.02)
        self.q.update(market='OU',line=1.75,odds=dict(over=2,under=2))
        r=evaluate(self.f,self.q,self.m,1010)
        self.assertAlmostEqual(r['ev']['over'],-.4)
        self.assertEqual(r['probabilities']['under'],[0,.4,0,0,.6])
        self.assertEqual(r['production_gate'],'HOLD')

    def test_blocks(self):
        for row, changes in [(self.f,dict(status='FT',observed=969)),
                             (self.q,dict(source='other',status='SUSPENDED',quoted=1011,
                              kickoff=99,authorized=False,verified=False,line=.3,odds={},
                              score=[0,0],basis='REMAINING')),
                             (self.m,dict(calibrated=False,out_of_sample=False,
                              final_scores=[[0,0,1]],created=1011))]:
            for key,value in changes.items():
                with self.subTest(key=key):
                    old=row[key]
                    row[key]=value
                    self.assertIsNone(evaluate(self.f,self.q,self.m,1010)['ev'])
                    row[key]=old
        for row in (self.f,self.q,self.m):
            for key in list(row):
                old=row.pop(key)
                self.assertIsNone(evaluate(self.f,self.q,self.m,1010)['ev'],key)
                row[key]=old
