import unittest
from datetime import datetime, timedelta, timezone
from manifest_walk_forward import evaluate_manifest_walk_forward


def synthetic_records():
    base = datetime(2025, 1, 1, tzinfo=timezone.utc)
    rows = []
    for i in range(70):
        kickoff = base + timedelta(days=i)
        rows.append({
            "fixture_id": f"synthetic-{i}",
            "kickoff_utc": kickoff.isoformat(),
            "captured_utc": (kickoff - timedelta(hours=2)).isoformat(),
            "baseline_version": "synthetic-poisson",
            "challenger_version": "synthetic-dc",
            "baseline_probs": [0.4, 0.3, 0.3],
            "challenger_probs": [0.45, 0.3, 0.25],
            "result_available_utc": (kickoff + timedelta(hours=3)).isoformat(),
            "result_source_a": "synthetic-a",
            "result_source_b": "synthetic-b",
            "result_url_a": f"https://example.org/a/{i}",
            "result_url_b": f"https://example.org/b/{i}",
            "home_goals": i % 3, "away_goals": (i+1) % 3,
        })
    return rows


class ManifestWalkForwardTests(unittest.TestCase):
    def test_synthetic_evidence_gated_pair(self):
        result = evaluate_manifest_walk_forward(synthetic_records())
        self.assertGreater(result["walk_forward"]["test_fixture_count"], 0)
        self.assertFalse(result["promotion_eligible"])
        self.assertFalse(result["external_evidence_verified"])

    def test_missing_source_blocks_evaluation(self):
        rows = synthetic_records()
        del rows[0]["result_source_b"]
        with self.assertRaises(ValueError):
            evaluate_manifest_walk_forward(rows)

    def test_post_kickoff_capture_blocks_evaluation(self):
        rows = synthetic_records()
        rows[0]["captured_utc"] = rows[0]["kickoff_utc"]
        with self.assertRaises(ValueError):
            evaluate_manifest_walk_forward(rows)


if __name__ == "__main__":
    unittest.main()
