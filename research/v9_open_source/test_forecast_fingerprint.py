import unittest
from forecast_fingerprint import fingerprint_forecast


def sample():
    return {"fixture_id": "historical-example", "model_version": "poisson-research",
            "captured_utc": "2025-01-01T16:00:00Z",
            "kickoff_utc": "2025-01-01T18:00:00Z",
            "home_win": 0.4, "draw": 0.3, "away_win": 0.3,
            "model_inputs": {"home_rate": 1.2, "away_rate": 1.0}}


class ForecastFingerprintTests(unittest.TestCase):
    def test_deterministic_and_not_certified(self):
        a = fingerprint_forecast(sample())
        b = fingerprint_forecast(sample())
        self.assertEqual(a["forecast_sha256"], b["forecast_sha256"])
        self.assertEqual(len(a["forecast_sha256"]), 64)
        self.assertFalse(a["trusted_capture_time_verified"])
        self.assertFalse(a["promotion_eligible"])

    def test_modified_prediction_changes_digest(self):
        a = sample()
        b = sample()
        b.update(home_win=0.5, draw=0.2)
        self.assertNotEqual(fingerprint_forecast(a)["forecast_sha256"],
                            fingerprint_forecast(b)["forecast_sha256"])

    def test_timezone_normalization(self):
        a = sample()
        b = sample()
        b["captured_utc"] = "2025-01-01T17:00:00+01:00"
        self.assertEqual(fingerprint_forecast(a)["forecast_sha256"],
                         fingerprint_forecast(b)["forecast_sha256"])

    def test_post_kickoff_rejected(self):
        a = sample()
        a["captured_utc"] = a["kickoff_utc"]
        with self.assertRaises(ValueError):
            fingerprint_forecast(a)

    def test_invalid_probabilities_rejected(self):
        for v in (float("nan"), float("inf"), -0.1, True):
            a = sample()
            a["home_win"] = v
            with self.assertRaises(ValueError):
                fingerprint_forecast(a)

    def test_missing_model_inputs_rejected(self):
        a = sample()
        del a["model_inputs"]
        with self.assertRaises(ValueError):
            fingerprint_forecast(a)

    def test_model_inputs_affect_fingerprint(self):
        a = sample()
        b = sample()
        a["model_inputs"] = {"home_rate": 0.96, "away_rate": 1.74, "rho": 0.0}
        b["model_inputs"] = {"home_rate": 1.01, "away_rate": 1.74, "rho": 0.0}
        self.assertNotEqual(fingerprint_forecast(a)["forecast_sha256"],
                            fingerprint_forecast(b)["forecast_sha256"])

    def test_invalid_model_inputs_rejected(self):
        for bad in ({"home_rate": float("nan")}, {"rho": float("inf")},
                    {"flag": True}, {}, {"": 1.0}):
            a = sample()
            a["model_inputs"] = bad
            with self.assertRaises(ValueError):
                fingerprint_forecast(a)

    def test_future_capture_rejected(self):
        a = sample()
        a["captured_utc"] = "2099-01-01T16:00:00Z"
        a["kickoff_utc"] = "2099-01-01T18:00:00Z"
        with self.assertRaises(ValueError):
            fingerprint_forecast(a)


if __name__ == "__main__":
    unittest.main()
