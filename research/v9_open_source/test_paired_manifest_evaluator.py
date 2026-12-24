import unittest
from paired_manifest_evaluator import evaluate_paired_manifest


def sample():
    return {"fixture_id": "synthetic-1", "kickoff_utc": "2025-01-02T18:00:00Z",
            "captured_utc": "2025-01-02T16:00:00Z",
            "baseline_version": "poisson-1", "challenger_version": "dc-1",
            "baseline_probs": [0.4, 0.3, 0.3],
            "challenger_probs": [0.6, 0.2, 0.2],
            "result_available_utc": "2025-01-02T21:00:00Z",
            "result_source_a": "a", "result_source_b": "b",
            "result_url_a": "https://example.org/result/1",
            "result_url_b": "https://example.net/result/1",
            "home_goals": 1, "away_goals": 0}


class PairedManifestEvaluatorTests(unittest.TestCase):
    def test_synthetic_manifest_scores_and_never_promotes(self):
        result = evaluate_paired_manifest([sample()])
        self.assertEqual(result["fixture_count"], 1)
        self.assertEqual(len(result["manifest_sha256"]), 64)
        self.assertLess(result["challenger_log_loss"], result["baseline_log_loss"])
        self.assertEqual(result["same_host_fixture_count"], 0)
        self.assertFalse(result["independent_sources_authenticated"])
        self.assertEqual(result["certified_oos_sample_increment"], 0)
        self.assertEqual(result["production_gate"], "HOLD/DISABLED")

    def test_reject_same_model_versions(self):
        r = sample()
        r["challenger_version"] = r["baseline_version"]
        with self.assertRaises(ValueError):
            evaluate_paired_manifest([r])

    def test_reject_prediction_after_kickoff(self):
        r = sample()
        r["captured_utc"] = r["kickoff_utc"]
        with self.assertRaises(ValueError):
            evaluate_paired_manifest([r])

    def test_reject_same_hostname_even_with_distinct_urls(self):
        r = sample()
        r["result_url_b"] = "https://example.org/other-result"
        with self.assertRaises(ValueError):
            evaluate_paired_manifest([r])

    def test_reject_same_parent_domain(self):
        r = sample()
        r["result_url_a"] = "https://scores.example.org/a"
        r["result_url_b"] = "https://news.example.org/b"
        with self.assertRaises(ValueError):
            evaluate_paired_manifest([r])

    def test_reject_duplicate_fixture(self):
        with self.assertRaises(ValueError):
            evaluate_paired_manifest([sample(), sample()])


if __name__ == "__main__":
    unittest.main()
