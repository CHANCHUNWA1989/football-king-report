import unittest
from paired_evidence_manifest import validate_paired_evidence


def sample():
    return {"fixture_id": "f1", "kickoff_utc": "2025-01-02T18:00:00Z",
            "captured_utc": "2025-01-02T16:00:00Z",
            "baseline_version": "p1", "challenger_version": "dc1",
            "baseline_probs": [0.4, 0.3, 0.3], "challenger_probs": [0.45, 0.3, 0.25],
            "result_available_utc": "2025-01-02T21:00:00Z",
            "result_source_a": "source-a", "result_source_b": "source-b",
            "result_url_a": "https://example.org/a",
            "result_url_b": "https://example.org/b",
            "home_goals": 2, "away_goals": 1}


class PairedEvidenceTests(unittest.TestCase):
    def test_manifest_deterministic_not_authenticated(self):
        a = validate_paired_evidence([sample()])
        b = validate_paired_evidence([sample()])
        self.assertEqual(a["manifest_sha256"], b["manifest_sha256"])
        self.assertFalse(a["independent_sources_authenticated"])

    def test_reject_post_kickoff_prediction(self):
        r = sample()
        r["captured_utc"] = r["kickoff_utc"]
        with self.assertRaises(ValueError):
            validate_paired_evidence([r])

    def test_reject_same_source(self):
        r = sample()
        r["result_source_b"] = r["result_source_a"]
        with self.assertRaises(ValueError):
            validate_paired_evidence([r])

    def test_reject_duplicate_fixture(self):
        with self.assertRaises(ValueError):
            validate_paired_evidence([sample(), sample()])


if __name__ == "__main__":
    unittest.main()
