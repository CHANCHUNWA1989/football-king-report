import unittest
from datetime import datetime, timedelta, timezone
from paired_evaluation import Prediction
from paired_walk_forward import evaluate_walk_forward_pair


class PairedWalkForwardTests(unittest.TestCase):
    def setUp(self):
        base = datetime(2025, 1, 1, tzinfo=timezone.utc)
        self.a = [Prediction(f"f{i}", base + timedelta(days=i),
                             base + timedelta(days=i, hours=-2),
                             (0.4, 0.3, 0.3), i % 3) for i in range(70)]
        self.b = [Prediction(p.fixture_id, p.kickoff_utc, p.captured_utc,
                             (0.5, 0.25, 0.25), p.outcome) for p in self.a]
        self.available = {p.fixture_id: p.kickoff_utc + timedelta(hours=3)
                          for p in self.a}

    def test_paired_folds(self):
        r = evaluate_walk_forward_pair(self.a, self.b, self.available)
        self.assertGreater(r["test_fixture_count"], 0)
        self.assertFalse(r["promotion_eligible"])
        self.assertEqual(r["paired"]["sample_size"], r["test_fixture_count"])

    def test_reject_mismatched_outcome(self):
        p = self.b[0]
        self.b[0] = Prediction(p.fixture_id, p.kickoff_utc, p.captured_utc,
                               p.probs, (p.outcome + 1) % 3)
        with self.assertRaises(ValueError):
            evaluate_walk_forward_pair(self.a, self.b, self.available)

    def test_reject_mismatched_capture(self):
        p = self.b[0]
        self.b[0] = Prediction(p.fixture_id, p.kickoff_utc,
                               p.captured_utc - timedelta(hours=1), p.probs, p.outcome)
        with self.assertRaises(ValueError):
            evaluate_walk_forward_pair(self.a, self.b, self.available)


if __name__ == "__main__":
    unittest.main()
