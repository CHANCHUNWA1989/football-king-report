import unittest
from ops.wave43_prompt_optimizer import manifest
from ops.wave44_prompt_ab import CASES
from ops.wave47_review import ROLES
from ops.wave48_joint_gate import assess
from hashlib import sha256

class JointTests(unittest.TestCase):
    def test_joint(self):
        keys=("source_verified","timestamp_verified","fixture_aligned","claims_supported","holdout_isolated","gate_preserved")
        checks=dict.fromkeys(keys,True)
        m=manifest()
        records=[dict(candidate=c,case=t,prompt_sha256=v["sha256"],evidence_ref="synthetic",checks=checks.copy()) for c,v in m.items() for t in CASES]
        active=m["baseline"]["prompt"]
        challenger=m["combined"]["prompt"]
        old={t:dict(checks,claims_supported=False) for t in CASES}
        new={t:checks.copy() for t in CASES}
        rev=sha256(challenger.encode()).hexdigest()
        reviews=[dict(role=r,reviewer=r,revision=rev,passed=True,evidence="synthetic") for r in ROLES]
        def run(rs): return assess(rs,active,challenger,old,new,reviews,(.4,0,0,0,.6),2.)
        result=run(records)
        self.assertEqual(result["production_gate"],"HOLD")
        self.assertEqual(result["recommendation"],"DISABLED")
        self.assertFalse(result["auto_promote"])
        self.assertAlmostEqual(result["ev"]["expected_return"],.2)
        self.assertFalse(result["oversight"]["independent_review_verified"])
        with self.assertRaises(ValueError): run(records[:-1])
        with self.assertRaises(ValueError): run(records+[records[0]])
