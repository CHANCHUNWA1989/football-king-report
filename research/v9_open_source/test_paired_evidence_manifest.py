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
            "result_url_b": "https://example.net/b",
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

    def test_same_host_is_reported_but_not_authenticated(self):
        record = sample()
        record["result_url_b"] = "https://example.org/other"
        result = validate_paired_evidence([record])
        self.assertEqual(result["same_host_fixture_count"], 1)
        self.assertFalse(result["all_result_pairs_distinct_hosts"])
        self.assertFalse(result["independent_sources_authenticated"])

    def test_same_parent_domain_not_authenticated_at_intake(self):
        record = sample()
        record["result_url_a"] = "https://scores.example.org/a"
        record["result_url_b"] = "https://news.example.org/b"
        result = validate_paired_evidence([record])
        self.assertFalse(result["independent_sources_authenticated"])

    def test_distinct_hosts_still_not_authenticated(self):
        record = sample()
        record["result_url_b"] = "https://other.example.net/b"
        result = validate_paired_evidence([record])
        self.assertEqual(result["same_host_fixture_count"], 0)
        self.assertTrue(result["all_result_pairs_distinct_hosts"])
        self.assertFalse(result["independent_sources_authenticated"])

    def test_reject_malformed_https_source(self):
        record = sample()
        record["result_url_b"] = "https://"
        with self.assertRaises(ValueError):
            validate_paired_evidence([record])

    def test_reject_forged_certification_flags(self):
        for key in ("independent_sources_authenticated",
                    "immutable_capture_verified", "promotion_eligible"):
            record = sample()
            record[key] = True
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_paired_evidence([record])

    def test_reject_spoofed_pre_kickoff_verification(self):
        record = sample()
        record["pre_kickoff_verified"] = True
        with self.assertRaises(ValueError):
            validate_paired_evidence([record])

    def test_reject_malformed_and_naive_timestamps(self):
        for bad in ("not-a-date", "2025-01-02T16:00:00", "", 123):
            record = sample()
            record["captured_utc"] = bad
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                validate_paired_evidence([record])

    def test_reject_result_available_before_kickoff(self):
        record = sample()
        record["result_available_utc"] = record["captured_utc"]
        with self.assertRaises(ValueError):
            validate_paired_evidence([record])

    def test_timezone_offsets_cannot_bypass_chronology(self):
        record = sample()
        # 20:00 at +04:00 equals 16:00 UTC and remains pre-kickoff.
        record["captured_utc"] = "2025-01-02T20:00:00+04:00"
        self.assertEqual(validate_paired_evidence([record])["fixture_count"], 1)
        # 23:00 at +04:00 equals 19:00 UTC: after 18:00 UTC kickoff.
        record["captured_utc"] = "2025-01-02T23:00:00+04:00"
        with self.assertRaises(ValueError):
            validate_paired_evidence([record])

    def test_result_availability_offset_cannot_precede_kickoff(self):
        record = sample()
        # 20:00 at +04:00 is 16:00 UTC, before kickoff.
        record["result_available_utc"] = "2025-01-02T20:00:00+04:00"
        with self.assertRaises(ValueError):
            validate_paired_evidence([record])

    def test_reject_duplicate_fixture(self):
        with self.assertRaises(ValueError):
            validate_paired_evidence([sample(), sample()])


if __name__ == "__main__":
    unittest.main()
