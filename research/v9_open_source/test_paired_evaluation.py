import unittest
from datetime import datetime, timedelta, timezone
from paired_evaluation import Prediction, compare_paired, scores, paired_mean_ci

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

    def test_ci_rejects_small_samples(self):
        with self.assertRaises(ValueError):
            paired_mean_ci([0.0] * 29)

    def test_ci_constant_differences(self):
        lower, upper = paired_mean_ci([-0.1] * 30)
        self.assertAlmostEqual(lower, -0.1)
        self.assertAlmostEqual(upper, -0.1)

    def test_never_promotes_from_exploratory_scores(self):
        a = [pred(str(i), (.4, .3, .3)) for i in range(30)]
        b = [pred(str(i), (.8, .1, .1)) for i in range(30)]
        result = compare_paired(a, b)
        self.assertIsNotNone(result["exploratory_normal_95pct_ci"])
        self.assertFalse(result["promotion_eligible"])
        self.assertTrue(result["research_only"])

    def test_challenger_improvement_is_negative(self):
        result = compare_paired([pred("a", (.4, .3, .3))], [pred("a", (.8, .1, .1))])
        self.assertEqual(result["sample_size"], 1)
        self.assertLess(result["mean_delta_challenger_minus_baseline"]["log_loss"], 0)

if __name__ == "__main__":
    unittest.main()
