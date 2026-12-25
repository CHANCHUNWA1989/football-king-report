import unittest
from ops.wave47_review import review,ROLES
class ReviewTests(unittest.TestCase):
    def test_complete(self):
        rev="a"*64
        rows=[dict(role=r,reviewer=r,revision=rev,passed=True,evidence="synthetic") for r in ROLES]
        result=review(rows,rev)
        self.assertTrue(result["unanimous_claim"])
        self.assertFalse(result["independent_review_verified"])
        self.assertFalse(result["auto_promote"])
        self.assertFalse(review(rows[:-1],rev)["unanimous_claim"])
        rows[-1]["passed"]=False
        self.assertFalse(review(rows,rev)["unanimous_claim"])
        rows[-1]["reviewer"]=rows[0]["reviewer"]
        with self.assertRaises(ValueError): review(rows,rev)
