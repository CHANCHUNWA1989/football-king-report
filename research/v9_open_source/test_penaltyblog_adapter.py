import unittest
from datetime import datetime, timezone, timedelta
import penaltyblog_adapter
from penaltyblog_adapter import fit_penaltyblog_poisson, predict_1x2


class AdapterTests(unittest.TestCase):
    def test_future_result_rejected_before_dependency_import(self):
        now = datetime(2026, 11, 30, tzinfo=timezone.utc)
        rows = [{"kickoff_utc": now - timedelta(days=2),
                 "final_available_utc": now + timedelta(days=1),
                 "home_team": "A", "away_team": "B", "home_goals": 1, "away_goals": 0}]
        with self.assertRaises(ValueError):
            fit_penaltyblog_poisson(rows, captured_utc=now)

    def test_upstream_probability_shape(self):
        class Result:
            home_win, draw, away_win = 0.5, 0.3, 0.2
        class Model:
            def predict(self, home, away):
                return Result()
        result = predict_1x2(Model(), "A", "B")
        self.assertEqual(result["probs"], [0.5, 0.3, 0.2])
        self.assertFalse(result["promotion_eligible"])

    def test_bivariate_poisson_requires_training_result_between_kickoff_and_cutoff(self):
        now = datetime(2026, 11, 30, tzinfo=timezone.utc)
        row = {"kickoff_utc": now - timedelta(days=1),
               "final_available_utc": now - timedelta(days=2),
               "home_team": "A", "away_team": "B", "home_goals": 1, "away_goals": 0}
        for invalid in (row["final_available_utc"], row["kickoff_utc"], now, now + timedelta(hours=1)):
            with self.subTest(available=invalid), self.assertRaisesRegex(
                    ValueError, "future or unavailable training result"):
                penaltyblog_adapter.fit_penaltyblog_bivariate_poisson(
                    [{**row, "final_available_utc": invalid}], captured_utc=now,
                )

    def test_bad_probability_rejected(self):
        class Result:
            home_win, draw, away_win = 0.5, 0.3, 0.4
        class Model:
            def predict(self, home, away):
                return Result()
        with self.assertRaises(ValueError):
            predict_1x2(Model(), "A", "B")


if __name__ == "__main__":
    unittest.main()
