import unittest
from datetime import datetime, timezone, timedelta
from rho_fitting import fit_rho


def rows():
    base = datetime(2025, 1, 1, tzinfo=timezone.utc)
    return [{"kickoff_utc": base + timedelta(days=i),
             "final_available_utc": base + timedelta(days=i, hours=3),
             "home_goals": i % 3, "away_goals": (i+1) % 3,
             "home_rate": 1.4, "away_rate": 1.1} for i in range(40)]


class RhoFittingTests(unittest.TestCase):
    def test_fit(self):
        r = fit_rho(rows(), captured_utc=datetime(2025, 3, 1, tzinfo=timezone.utc))
        self.assertTrue(-.2 <= r["rho"] <= .2)
        self.assertFalse(r["promotion_eligible"])

    def test_reject_future_results(self):
        data = rows()
        data[-1]["final_available_utc"] = datetime(2025, 4, 1, tzinfo=timezone.utc)
        with self.assertRaises(ValueError):
            fit_rho(data, captured_utc=datetime(2025, 3, 1, tzinfo=timezone.utc))

    def test_reject_small_sample(self):
        with self.assertRaises(ValueError):
            fit_rho(rows()[:10], captured_utc=datetime(2025, 3, 1, tzinfo=timezone.utc))


if __name__ == "__main__":
    unittest.main()
