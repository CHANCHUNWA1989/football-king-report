"""Research-only deterministic adversarial stress suite for chronological evidence.

No production writes, no live bets, no network, no real predictive claims.
"""
import copy
import unittest
from datetime import datetime, timedelta, timezone
from paired_evidence_manifest import validate_paired_evidence
from evidence_eligibility_gate import classify_evidence


def synthetic_row(i):
    kickoff = datetime(2025, 1, 1, tzinfo=timezone.utc) + timedelta(days=i)
    return {"fixture_id": f"stress-{i}", "kickoff_utc": kickoff.isoformat(),
            "captured_utc": (kickoff-timedelta(hours=2)).isoformat(),
            "baseline_version": "synthetic-p", "challenger_version": "synthetic-dc",
            "baseline_probs": [0.4, 0.3, 0.3],
            "challenger_probs": [0.45, 0.3, 0.25],
            "result_available_utc": (kickoff+timedelta(hours=3)).isoformat(),
            "result_source_a": "synthetic-a", "result_source_b": "synthetic-b",
            "result_url_a": f"https://example.org/a/{i}",
            "result_url_b": f"https://example.org/b/{i}",
            "home_goals": i % 4, "away_goals": i % 3}


class AdversarialStressTests(unittest.TestCase):
    def test_1000_mutated_invalid_records_fail_closed(self):
        base = synthetic_row(1)
        cases = []
        for i in range(1000):
            row = copy.deepcopy(base)
            row["fixture_id"] = f"mutated-{i}"
            variant = i % 11
            if variant == 0:
                row.pop("captured_utc")
            elif variant == 1:
                row["captured_utc"] = row["kickoff_utc"]
            elif variant == 2:
                row["result_available_utc"] = row["kickoff_utc"]
            elif variant == 3:
                row["baseline_probs"] = [float("nan"), 0.5, 0.5]
            elif variant == 4:
                row["challenger_probs"] = [0.9, 0.9, -0.8]
            elif variant == 5:
                row["result_source_b"] = row["result_source_a"]
            elif variant == 6:
                row["result_url_b"] = row["result_url_a"]
            elif variant == 7:
                row["home_goals"] = -1
            elif variant == 8:
                row["baseline_version"] = ""
            elif variant == 9:
                row["result_url_a"] = "http://example.org/insecure"
            else:
                row["challenger_version"] = row["baseline_version"]
            cases.append(row)
        for row in cases:
            with self.subTest(fixture_id=row["fixture_id"]):
                with self.assertRaises(ValueError):
                    validate_paired_evidence([row])

    def test_1000_structurally_valid_not_promotable(self):
        rows = [synthetic_row(i) for i in range(1000)]
        r = classify_evidence(rows)
        self.assertEqual(r["fixture_count"], 1000)
        self.assertFalse(r["promotion_eligible"])
        self.assertEqual(r["production_gate"], "HOLD/DISABLED")


if __name__ == "__main__":
    unittest.main()
