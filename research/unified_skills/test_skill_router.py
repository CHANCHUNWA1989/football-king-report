import unittest
from skill_router import select_skill

class RouterTests(unittest.TestCase):
    def setUp(self):
        self.registry = dict(mode="research", production_gate="HOLD", allow_paid=False, allow_live_actions=False, skills=[dict(id="primary",role="retrieval",status="verified"),dict(id="backup",role="retrieval_fallback",status="verified")])
        self.good = dict(adapter_verified=True,free_quota_verified=True,source_timestamp_verified=True,healthy=True)
    def test_primary(self):
        self.assertEqual(select_skill("retrieval",{"primary":self.good,"backup":self.good},self.registry),"primary")
    def test_fallback(self):
        self.assertEqual(select_skill("retrieval",{"backup":self.good},self.registry),"backup")
    def test_no_health(self):
        self.assertIsNone(select_skill("retrieval",{},self.registry))
    def test_paid_blocked(self):
        self.registry["allow_paid"]=True
        self.assertIsNone(select_skill("retrieval",{"primary":self.good},self.registry))
    def test_unverified(self):
        self.registry["skills"][0]["status"]="unverified"
        self.assertIsNone(select_skill("retrieval",{"primary":self.good},self.registry))
    def test_missing_timestamp(self):
        health=dict(self.good)
        del health["source_timestamp_verified"]
        self.assertIsNone(select_skill("retrieval",{"primary":health},self.registry))
    def test_live_blocked(self):
        self.registry["allow_live_actions"]=True
        self.assertIsNone(select_skill("retrieval",{"primary":self.good},self.registry))
    def test_default_registry(self):
        self.assertIsNone(select_skill("retrieval",{}))

if __name__ == "__main__":
    unittest.main()
