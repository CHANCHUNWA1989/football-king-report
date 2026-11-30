import unittest
from evidence_eligibility_gate import classify_evidence


def row():
    return {"fixture_id": "fixture-1", "kickoff_utc": "2025-01-02T18:00:00Z",
            "captured_utc": "2025-01-02T16:00:00Z",
            "baseline_version": "p1", "challenger_version": "dc1",
            "baseline_probs": [0.4, 0.3, 0.3],
            "challenger_probs": [0.45, 0.3, 0.25],
            "result_available_utc": "2025-01-02T21:00:00Z",
            "result_source_a": "a", "result_source_b": "b",
            "result_url_a": "https://example.org/a",
            "result_url_b": "https://example.org/b",
            "home_goals": 2, "away_goals": 1}


class EvidenceEligibilityTests(unittest.TestCase):
    def test_missing_attestations_hold(self):
        r = classify_evidence([row()])
        self.assertEqual(r["production_gate"], "HOLD/DISABLED")
        self.assertFalse(r["promotion_eligible"])

    def test_self_asserted_attestation_cannot_promote(self):
        att = {"fixture_id": "fixture-1", "archive_sha256": "a" * 64,
               "verifier_id": "self", "verified_utc": "2025-01-03T00:00:00Z"}
        r = classify_evidence([row()], verifier_attestations=[att])
        self.assertTrue(r["attestation_metadata_complete"])
        self.assertFalse(r["independent_external_verification_performed"])
        self.assertFalse(r["promotion_eligible"])

    def test_attestation_before_result_availability_rejected(self):
        att = {"fixture_id": "fixture-1", "archive_sha256": "a" * 64,
               "verifier_id": "self", "verified_utc": "2025-01-02T19:00:00Z"}
        with self.assertRaises(ValueError):
            classify_evidence([row()], verifier_attestations=[att])

    def test_future_dated_attestation_rejected(self):
        att = {"fixture_id": "fixture-1", "archive_sha256": "a" * 64,
               "verifier_id": "self", "verified_utc": "2099-01-01T00:00:00Z"}
        with self.assertRaises(ValueError):
            classify_evidence([row()], verifier_attestations=[att])

    def test_unknown_attestation_rejected(self):
        att = {"fixture_id": "wrong", "archive_sha256": "a" * 64,
               "verifier_id": "self", "verified_utc": "2025-01-03T00:00:00Z"}
        with self.assertRaises(ValueError):
            classify_evidence([row()], verifier_attestations=[att])


if __name__ == "__main__":
    unittest.main()
