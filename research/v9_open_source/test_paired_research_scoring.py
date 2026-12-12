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

    def test_large_synthetic_paired_batch_is_finite_and_never_certified(self):
        from math import isfinite
        rows = []
        for i in range(10000):
            r = row()
            r["fixture_id"] = f"synthetic-{i}"
            r["home_goals"], r["away_goals"] = ((1, 0), (0, 0), (0, 1))[i % 3]
            rows.append(r)
        result = score_paired_1x2(rows)
        self.assertEqual(result["fixture_count"], 10000)
        for key in ("baseline_log_loss", "challenger_log_loss",
                    "baseline_brier", "challenger_brier",
                    "delta_log_loss_challenger_minus_baseline",
                    "delta_brier_challenger_minus_baseline"):
            self.assertTrue(isfinite(result[key]), key)
        self.assertEqual(result["certified_oos_sample_increment"], 0)
        self.assertEqual(result["production_gate"], "HOLD/DISABLED")

    def test_nonfinite_and_invalid_probability_vectors_rejected(self):
        for bad in ([float("nan"), 0.5, 0.5],
                    [float("inf"), 0, 0], [-0.1, 0.5, 0.6],
                    [0.2, 0.2, 0.2], [True, 0.4, 0.6]):
            r = row()
            r["challenger_probs"] = bad
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                score_paired_1x2([r])

    def test_empty_rejected(self):
        with self.assertRaises(ValueError):
            score_paired_1x2([])


if __name__ == "__main__":
    unittest.main()
