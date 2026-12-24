"""Offline regression tests for evidence authentication."""
import unittest
import hashlib
import hmac
import json
from datetime import datetime, timezone, timedelta
from evidence_verifier import verify_evidence

class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 24, tzinfo=timezone.utc)
        self.key = b"x" * 32
        self.proof = dict(provider="firecrawl", account_tier_verified=True,
            endpoint_verified=True, no_overage_verified=True,
            maximum_cost_usd="0", checked_at=self.now.isoformat())

    def sign(self):
        return hmac.new(self.key, json.dumps(self.proof, sort_keys=True,
            separators=(",", ":"), allow_nan=False).encode(), hashlib.sha256).hexdigest()

    def test_valid(self):
        self.assertTrue(verify_evidence(self.proof, self.sign(), self.key, self.now))

    def test_tampering(self):
        sig = self.sign()
        self.proof["provider"] = "tinyfish"
        self.assertFalse(verify_evidence(self.proof, sig, self.key, self.now))

    def test_wrong_key(self):
        self.assertFalse(verify_evidence(self.proof, self.sign(), b"y"*32, self.now))

    def test_short_key(self):
        self.assertFalse(verify_evidence(self.proof, self.sign(), b"x", self.now))

    def test_stale(self):
        self.assertFalse(verify_evidence(self.proof, self.sign(), self.key, self.now+timedelta(seconds=301)))

    def test_paid(self):
        self.proof["maximum_cost_usd"] = "0.001"
        self.assertFalse(verify_evidence(self.proof, self.sign(), self.key, self.now))

    def test_unverified(self):
        self.proof["no_overage_verified"] = False
        self.assertFalse(verify_evidence(self.proof, self.sign(), self.key, self.now))

if __name__ == "__main__":
    unittest.main()
