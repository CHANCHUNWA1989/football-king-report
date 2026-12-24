import unittest
from real_fixture_intake_gate import classify_real_fixture_intake


def fixture():
    return {"fixture_id": "cagliari-milan-20261130",
            "kickoff_utc": "2026-11-30T19:45:00Z",
            "source_urls": ["https://www.acmilan.com/en/news/articles/serie-a/2026-11-30/cagliari-vs-ac-milan-match-preview"]}


class RealFixtureIntakeTests(unittest.TestCase):
    def test_public_preview_never_counts_as_certified_prediction(self):
        result = classify_real_fixture_intake(fixture())
        self.assertEqual(result["certified_oos_sample_increment"], 0)
        self.assertFalse(result["promotion_eligible"])
        self.assertEqual(result["production_gate"], "HOLD/DISABLED")

    def test_self_asserted_capture_is_still_unverified(self):
        row = fixture()
        # Use a fixed historical fixture so this test remains valid on any CI date.
        row["kickoff_utc"] = "2025-01-02T19:45:00Z"
        row["forecast"] = {"captured_utc": "2025-01-02T18:00:00Z",
                           "model_version": "research-poisson"}
        result = classify_real_fixture_intake(row)
        self.assertTrue(result["forecast_metadata_present"])
        self.assertFalse(result["immutable_forecast_capture_verified"])
        self.assertEqual(result["certified_oos_sample_increment"], 0)

    def test_post_kickoff_capture_rejected(self):
        row = fixture()
        row["forecast"] = {"captured_utc": row["kickoff_utc"], "model_version": "v9.2"}
        with self.assertRaises(ValueError):
            classify_real_fixture_intake(row)

    def test_missing_or_naive_kickoff_rejected(self):
        for bad in ("2026-11-30T19:45:00", "not-a-time"):
            row = fixture()
            row["kickoff_utc"] = bad
            with self.assertRaises(ValueError):
                classify_real_fixture_intake(row)

    def test_malformed_https_urls_rejected(self):
        for url in ("https://", "https://user:pass@example.org/a",
                    "http://example.org/a", "https:///missing-host"):
            with self.subTest(url=url):
                row = fixture()
                row["source_urls"] = [url]
                with self.assertRaises(ValueError):
                    classify_real_fixture_intake(row)

    def test_future_forecast_capture_rejected(self):
        row = fixture()
        row["kickoff_utc"] = "2099-01-02T00:00:00Z"
        row["forecast"] = {"captured_utc": "2099-01-01T00:00:00Z",
                           "model_version": "research-poisson"}
        with self.assertRaises(ValueError):
            classify_real_fixture_intake(row)

    def test_no_source_rejected(self):
        row = fixture()
        row["source_urls"] = []
        with self.assertRaises(ValueError):
            classify_real_fixture_intake(row)


if __name__ == "__main__":
    unittest.main()
