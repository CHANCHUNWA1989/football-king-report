"""Actual installed penaltyblog model integration smoke test (synthetic only)."""
import unittest
from datetime import datetime, timedelta, timezone
from penaltyblog_adapter import fit_penaltyblog_poisson, predict_1x2


class RealPenaltyblogIntegration(unittest.TestCase):
    def test_fit_and_predict_on_synthetic_history(self):
        base = datetime(2025, 1, 1, tzinfo=timezone.utc)
        teams = ("Alpha", "Bravo", "Charlie", "Delta")
        rows = []
        for i in range(48):
            home = teams[i % 4]
            away = teams[(i + 1 + (i // 4) % 3) % 4]
            if home == away:
                away = teams[(i + 2) % 4]
            rows.append({"kickoff_utc": base + timedelta(days=i),
                         "final_available_utc": base + timedelta(days=i, hours=3),
                         "home_team": home, "away_team": away,
                         "home_goals": (i * 3 + 1) % 4,
                         "away_goals": (i * 7 + 2) % 3})
        model = fit_penaltyblog_poisson(rows, captured_utc=base + timedelta(days=60))
        result = predict_1x2(model, "Alpha", "Bravo")
        self.assertAlmostEqual(sum(result["probs"]), 1, places=5)
        self.assertFalse(result["promotion_eligible"])


if __name__ == "__main__":
    unittest.main()
