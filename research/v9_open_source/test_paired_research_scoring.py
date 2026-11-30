import unittest
from math import log
from paired_research_scoring import score_paired_1x2


def row():
    return {"fixture_id": "synthetic-1", "home_goals": 1, "away_goals": 0,
            "baseline_probs": [0.4, 0.3, 0.3],
            "challenger_probs": [0.6, 0.2, 0.2]}


class PairedResearchScoringTests(unittest.TestCase):
    def test_synthetic_paired_scores_and_hold(self):
        result = score_paired_1x2([row()])
        self.assertAlmostEqual(result["baseline_log_loss"], -log(0.4))
        self.assertAlmostEqual(result["challenger_log_loss"], -log(0.6))
        self.assertAlmostEqual(result["baseline_brier"], 0.54)
        self.assertAlmostEqual(result["challenger_brier"], 0.24)
        self.assertLess(result["delta_log_loss_challenger_minus_baseline"], 0)
        self.assertEqual(result["certified_oos_sample_increment"], 0)
        self.assertFalse(result["promotion_eligible"])

    def test_duplicate_fixture_rejected(self):
        with self.assertRaises(ValueError):
            score_paired_1x2([row(), row()])

    def test_zero_observed_probability_rejected(self):
        r = row()
        r["baseline_probs"] = [0.0, 0.5, 0.5]
        with self.assertRaises(ValueError):
            score_paired_1x2([r])

    def test_invalid_final_score_rejected(self):
        r = row()
        r["home_goals"] = True
        with self.assertRaises(ValueError):
            score_paired_1x2([r])

    def test_empty_rejected(self):
        with self.assertRaises(ValueError):
            score_paired_1x2([])


if __name__ == "__main__":
    unittest.main()
