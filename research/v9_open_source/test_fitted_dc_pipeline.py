import unittest
from datetime import datetime, timedelta, timezone
from fitted_dc_pipeline import forecast_with_fitted_rho


class FittedDCPipelineTests(unittest.TestCase):
    def setUp(self):
        self.base = datetime(2025, 1, 1, tzinfo=timezone.utc)
        self.history = [{"kickoff_utc": self.base + timedelta(days=i),
                         "final_available_utc": self.base + timedelta(days=i, hours=3),
                         "home_goals": i % 3, "away_goals": (i + 1) % 3,
                         "home_rate": 1.4, "away_rate": 1.1}
                        for i in range(40)]
        for i, row in enumerate(self.history):
            row["fixture_id"] = f"match-{i}"
        self.evidence = [{"fixture_id": row["fixture_id"],
                          "kickoff_utc": row["kickoff_utc"],
                          "rate_available_utc": row["kickoff_utc"] - timedelta(hours=2),
                          "rate_captured_utc": row["kickoff_utc"] - timedelta(hours=1),
                          "source_id": "synthetic", "source_url": "https://example.org/synthetic",
                          "home_rate": row["home_rate"], "away_rate": row["away_rate"]}
                         for row in self.history]

    def test_forecast(self):
        result = forecast_with_fitted_rho(
            self.history, captured_utc=self.base + timedelta(days=50),
            kickoff_utc=self.base + timedelta(days=51),
            home_rate=1.5, away_rate=1.2, rate_provenance=self.evidence)
        self.assertAlmostEqual(sum(result["probs"]), 1)
        self.assertFalse(result["promotion_eligible"])
        self.assertEqual(result["training_count"], 40)

    def test_missing_provenance_rejected(self):
        with self.assertRaises(ValueError):
            forecast_with_fitted_rho(self.history,
                captured_utc=self.base + timedelta(days=50),
                kickoff_utc=self.base + timedelta(days=51),
                home_rate=1.5, away_rate=1.2)

    def test_reject_after_kickoff(self):
        with self.assertRaises(ValueError):
            forecast_with_fitted_rho(
                self.history, captured_utc=self.base + timedelta(days=51),
                kickoff_utc=self.base + timedelta(days=51),
                home_rate=1.5, away_rate=1.2)

    def test_reject_future_training_result(self):
        self.history[0]["final_available_utc"] = self.base + timedelta(days=55)
        with self.assertRaises(ValueError):
            forecast_with_fitted_rho(
                self.history, captured_utc=self.base + timedelta(days=50),
                kickoff_utc=self.base + timedelta(days=51),
                home_rate=1.5, away_rate=1.2)


if __name__ == "__main__":
    unittest.main()
