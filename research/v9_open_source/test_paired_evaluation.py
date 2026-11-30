import unittest
from datetime import datetime, timedelta, timezone
from paired_evaluation import Prediction, compare_paired, scores

T = datetime(2026, 11, 30, 20, tzinfo=timezone.utc)

def pred(fixture, probs, outcome=0, captured=None):
    return Prediction(fixture, T, captured or T-timedelta(hours=2), probs, outcome)

class EvaluationTests(unittest.TestCase):
    def test_perfect_forecast(self):
        result = scores(pred("a", (1.0, 0.0, 0.0)))
        self.assertAlmostEqual(result["brier"], 0)
        self.assertAlmostEqual(result["rps"], 0)
        self.assertAlmostEqual(result["log_loss"], 0)

    def test_future_information_rejected(self):
        with self.assertRaises(ValueError):
            scores(pred("a", (.5, .3, .2), captured=T))

    def test_non_normalized_rejected(self):
        with self.assertRaises(ValueError):
            scores(pred("a", (.5, .3, .3)))

    def test_pairing_rejected(self):
        with self.assertRaises(ValueError):
            compare_paired([pred("a", (.5, .3, .2))], [pred("b", (.6, .2, .2))])

    def test_challenger_improvement_is_negative(self):
        result = compare_paired([pred("a", (.4, .3, .3))], [pred("a", (.8, .1, .1))])
        self.assertEqual(result["sample_size"], 1)
        self.assertLess(result["mean_delta_challenger_minus_baseline"]["log_loss"], 0)

if __name__ == "__main__":
    unittest.main()
