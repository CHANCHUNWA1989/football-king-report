"""Deterministic offline V9.1 stress tests; synthetic inputs, no network or trades."""
import math
import random
import time
import tracemalloc
import unittest
from datetime import datetime, timedelta, timezone
from paired_evaluation import Prediction, compare_paired, validate
from availability_walk_forward import available_result_folds
from paired_evidence_manifest import validate_paired_evidence


def synthetic_predictions(n=10000, seed=91):
    rng = random.Random(seed)
    base = datetime(2025, 1, 1, tzinfo=timezone.utc)
    rows = []
    available = {}
    for i in range(n):
        kickoff = base + timedelta(minutes=30 * i)
        p = Prediction(f"stress-{i}", kickoff, kickoff-timedelta(hours=2),
                       (0.42, 0.28, 0.30), rng.randrange(3))
        rows.append(p)
        available[p.fixture_id] = kickoff + timedelta(hours=3)
    return rows, available


class V91StressTests(unittest.TestCase):
    def test_ten_thousand_fixture_load(self):
        tracemalloc.start()
        started = time.monotonic()
        try:
            baseline, available = synthetic_predictions()
            challenger = [Prediction(p.fixture_id, p.kickoff_utc, p.captured_utc,
                                     (0.40, 0.30, 0.30), p.outcome) for p in baseline]
            folds = available_result_folds(baseline, available, min_train=1000,
                                          test_size=1000, embargo_hours=24)
            paired = compare_paired(baseline, challenger)
            elapsed = time.monotonic() - started
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertEqual(paired["sample_size"], 10000)
        self.assertGreaterEqual(len(folds), 5)
        self.assertTrue(all(math.isfinite(v) for v in
                            paired["mean_delta_challenger_minus_baseline"].values()))
        print(f"STRESS_SYNTHETIC fixtures=10000 folds={len(folds)} elapsed_s={elapsed:.2f} peak_mib={peak/1048576:.1f} research_only=true")
        # No arbitrary performance gate: runner speed varies across CI environments.

    def test_bad_probability_and_leakage_rejected(self):
        rows, _ = synthetic_predictions(3)
        p = rows[0]
        for bad in ((float("nan"), 0.5, 0.5), (float("inf"), 0, 0),
                    (-0.1, 0.5, 0.6), (0.2, 0.2, 0.2)):
            with self.assertRaises(ValueError):
                validate(Prediction(p.fixture_id, p.kickoff_utc, p.captured_utc,
                                    bad, p.outcome))
        with self.assertRaises(ValueError):
            validate(Prediction(p.fixture_id, p.kickoff_utc, p.kickoff_utc,
                                p.probs, p.outcome))

    def test_future_result_rejected(self):
        rows, available = synthetic_predictions(120)
        available["stress-0"] = rows[0].kickoff_utc - timedelta(seconds=1)
        with self.assertRaises(ValueError):
            available_result_folds(rows, available, min_train=30, test_size=10)

    def test_manifest_duplicate_and_bad_source_rejected(self):
        row = {"fixture_id": "stress-1", "kickoff_utc": "2025-01-02T18:00:00Z",
               "captured_utc": "2025-01-02T16:00:00Z",
               "baseline_version": "synthetic-p", "challenger_version": "synthetic-dc",
               "baseline_probs": [0.4, 0.3, 0.3], "challenger_probs": [0.5, 0.2, 0.3],
               "result_available_utc": "2025-01-02T21:00:00Z",
               "result_source_a": "a", "result_source_b": "b",
               "result_url_a": "https://example.org/a", "result_url_b": "https://example.org/b",
               "home_goals": 1, "away_goals": 0}
        with self.assertRaises(ValueError):
            validate_paired_evidence([row, row])
        row["result_url_b"] = "http://example.org/b"
        with self.assertRaises(ValueError):
            validate_paired_evidence([row])


if __name__ == "__main__":
    unittest.main()
