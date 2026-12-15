import unittest
from ops.v9_0_evidence_gate import evaluate

BASE = {
    "kickoff_utc": "2026-12-01T20:00:00Z",
    "captured_utc": "2026-12-01T18:00:00Z",
    "market_timestamp_utc": "2026-12-01T17:59:00Z",
    "market_source": "timestamped-market",
    "independent_sources": [
        {"provider": "a", "raw_digest_sha256": "digest-a", "receipt_uri": "archive:a"},
        {"provider": "b", "raw_digest_sha256": "digest-b", "receipt_uri": "archive:b"},
    ],
    "model_probability": "0.55", "decimal_odds": "2.0",
    "out_of_sample_validated": True,
}

class GateTests(unittest.TestCase):
    def test_complete_research_is_not_production(self):
        result = evaluate(BASE)
        self.assertEqual(result["status"], "RESEARCH_EVIDENCE_COMPLETE")
        self.assertEqual(result["verified_ev"], "0.100")
        self.assertFalse(result["production_authorized"])
    def test_missing_sources_holds(self):
        candidate = dict(BASE, independent_sources=[])
        self.assertEqual(evaluate(candidate)["status"], "HOLD")
    def test_post_kickoff_capture_holds(self):
        candidate = dict(BASE, captured_utc="2026-12-01T20:01:00Z")
        self.assertIn("NOT_PREMATCH", evaluate(candidate)["reasons"])
    def test_no_oos_holds(self):
        self.assertIn("OOS_VALIDATION_REQUIRED", evaluate(dict(BASE, out_of_sample_validated=False))["reasons"])
    def test_invalid_odds_holds(self):
        self.assertIsNone(evaluate(dict(BASE, decimal_odds="NaN"))["verified_ev"])
    def test_same_provider_holds(self):
        candidate = dict(BASE, independent_sources=[BASE["independent_sources"][0]] * 2)
        self.assertIn("INDEPENDENT_PROVIDERS_REQUIRED", evaluate(candidate)["reasons"])
    def test_empty_candidate_holds(self):
        self.assertEqual(evaluate(None)["status"], "HOLD")

if __name__ == "__main__":
    unittest.main()
