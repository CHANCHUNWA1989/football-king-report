import unittest
from ops.wave43_prompt_optimizer import manifest,score
class PromptTests(unittest.TestCase):
    def test_manifest(self):
        self.assertEqual(manifest(),manifest())
        self.assertEqual(len({v["sha256"] for v in manifest().values()}),4)
    def test_rubric(self):
        c=dict.fromkeys(("source_verified","timestamp_verified","fixture_aligned","claims_supported","holdout_isolated","gate_preserved"),True)
        self.assertTrue(score(c)["eligible_for_review"])
        for k in c:
            self.assertFalse(score(dict(c,**{k:False}))["eligible_for_review"])
        with self.assertRaises(ValueError): score({})
        self.assertEqual(score(c)["production_gate"],"HOLD")
