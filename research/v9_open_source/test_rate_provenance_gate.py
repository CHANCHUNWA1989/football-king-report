import unittest
from datetime import datetime, timedelta, timezone
from rate_provenance_gate import validate_rate_provenance


class RateProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.base = datetime(2025, 1, 1, tzinfo=timezone.utc)
        self.row = {"fixture_id": "m1", "kickoff_utc": self.base + timedelta(days=1),
                    "rate_available_utc": self.base,
                    "rate_captured_utc": self.base + timedelta(hours=1),
                    "source_id": "feed-a", "source_url": "https://example.org/archive/m1",
                    "home_rate": 1.3, "away_rate": 1.1}
        self.cutoff = self.base + timedelta(days=3)

    def test_valid_timestamp_evidence_is_not_source_authentication(self):
        r = validate_rate_provenance([self.row], captured_utc=self.cutoff)
        self.assertTrue(r["timestamp_checks_passed"])
        self.assertFalse(r["external_source_verified"])
        self.assertFalse(r["promotion_eligible"])

    def test_reject_post_kickoff_rate(self):
        self.row["rate_captured_utc"] = self.base + timedelta(days=2)
        with self.assertRaises(ValueError):
            validate_rate_provenance([self.row], captured_utc=self.cutoff)

    def test_reject_nonfinite_and_nonpositive_rates(self):
        for invalid in (float("nan"), float("inf"), -1.0, 0, True):
            with self.subTest(invalid=invalid):
                row = dict(self.row)
                row["home_rate"] = invalid
                with self.assertRaises(ValueError):
                    validate_rate_provenance([row], captured_utc=self.cutoff)

    def test_reject_duplicate_fixture(self):
        with self.assertRaises(ValueError):
            validate_rate_provenance([self.row, self.row], captured_utc=self.cutoff)

    def test_reject_missing_source(self):
        self.row.pop("source_url")
        with self.assertRaises(ValueError):
            validate_rate_provenance([self.row], captured_utc=self.cutoff)


if __name__ == "__main__":
    unittest.main()
