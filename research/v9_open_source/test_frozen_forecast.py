import unittest
from frozen_forecast import freeze_forecast, settle_forecast


def forecast():
    return {"fixture_id": "synthetic-1", "model_version": "v9",
            "captured_utc": "2026-11-30T12:00:00Z",
            "kickoff_utc": "2026-11-30T18:00:00Z",
            "probs": [.5, .3, .2]}


def result(source, fixture="synthetic-1"):
    return {"fixture_id": fixture, "source_id": source,
            "source_url": "https://example.org/" + source,
            "status": "final", "home_goals": 2, "away_goals": 1}


class FrozenForecastTests(unittest.TestCase):
    def test_valid_freeze(self):
        self.assertEqual(freeze_forecast(forecast())["model_version"], "v9")

    def test_reject_post_match_outcome(self):
        x = forecast()
        x["outcome"] = 0
        with self.assertRaises(ValueError):
            freeze_forecast(x)

    def test_reject_post_kickoff(self):
        x = forecast()
        x["captured_utc"] = "2026-11-30T19:00:00Z"
        with self.assertRaises(ValueError):
            freeze_forecast(x)

    def test_settle_after_two_source_agreement(self):
        r = settle_forecast(forecast(), result("a"), result("b"))
        self.assertEqual(r["outcome"], 0)
        self.assertFalse(r["promotion_eligible"])

    def test_reject_wrong_fixture(self):
        with self.assertRaises(ValueError):
            settle_forecast(forecast(), result("a", "other"), result("b", "other"))


if __name__ == "__main__":
    unittest.main()
