import unittest
from datetime import datetime, timezone, timedelta
from rho_fitting import fit_rho


def rows():
    base = datetime(2025, 1, 1, tzinfo=timezone.utc)
    return [{"fixture_id": f"m-{i}", "kickoff_utc": base + timedelta(days=i),
             "final_available_utc": base + timedelta(days=i, hours=3),
             "home_goals": i % 3, "away_goals": (i+1) % 3,
             "home_rate": 1.4, "away_rate": 1.1} for i in range(40)]


def provenance(history):
    return [{"fixture_id": r["fixture_id"], "kickoff_utc": r["kickoff_utc"],
             "rate_available_utc": r["kickoff_utc"]-timedelta(hours=2),
             "rate_captured_utc": r["kickoff_utc"]-timedelta(hours=1),
             "source_id": "synthetic", "source_url": "https://example.org/synthetic",
             "home_rate": r["home_rate"], "away_rate": r["away_rate"]} for r in history]


class RhoFittingTests(unittest.TestCase):
    def test_fit(self):
        r = fit_rho(rows(), captured_utc=datetime(2025, 3, 1, tzinfo=timezone.utc), rate_provenance=provenance(rows()))
        self.assertTrue(-.2 <= r["rho"] <= .2)
        self.assertFalse(r["promotion_eligible"])

    def test_reject_future_results(self):
        data = rows()
        data[-1]["final_available_utc"] = datetime(2025, 4, 1, tzinfo=timezone.utc)
        with self.assertRaises(ValueError):
            fit_rho(data, captured_utc=datetime(2025, 3, 1, tzinfo=timezone.utc), rate_provenance=provenance(data))

    def test_reject_result_available_before_kickoff(self):
        history = rows()
        history[0]["final_available_utc"] = history[0]["kickoff_utc"] - timedelta(seconds=1)
        with self.assertRaises(ValueError):
            fit_rho(history, captured_utc=datetime(2025, 3, 1, tzinfo=timezone.utc),
                    rate_provenance=provenance(history))

    def test_reject_direct_call_without_provenance(self):
        with self.assertRaises(ValueError):
            fit_rho(rows(), captured_utc=datetime(2025, 3, 1, tzinfo=timezone.utc))

    def test_reject_post_kickoff_rate_provenance(self):
        history = rows()
        evidence = provenance(history)
        evidence[0]["rate_captured_utc"] = history[0]["kickoff_utc"] + timedelta(hours=1)
        with self.assertRaises(ValueError):
            fit_rho(history, captured_utc=datetime(2025, 3, 1, tzinfo=timezone.utc), rate_provenance=evidence)

    def test_reject_rate_mismatch(self):
        history = rows()
        evidence = provenance(history)
        evidence[0]["home_rate"] = 1.7
        with self.assertRaises(ValueError):
            fit_rho(history, captured_utc=datetime(2025, 3, 1, tzinfo=timezone.utc), rate_provenance=evidence)

    def test_reject_small_sample(self):
        with self.assertRaises(ValueError):
            fit_rho(rows()[:10], captured_utc=datetime(2025, 3, 1, tzinfo=timezone.utc), rate_provenance=provenance(rows()[:10]))


if __name__ == "__main__":
    unittest.main()
