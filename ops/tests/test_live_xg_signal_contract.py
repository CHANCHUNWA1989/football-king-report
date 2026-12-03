import unittest

from ops.live_xg_signal_contract import audit_window


def snap(clock, observed, captured, home, away, **overrides):
    row = {
        "fixture_id": "match-001",
        "provider_id": "provider-a",
        "xg_model_id": "model-v1",
        "clock_s": clock,
        "kickoff_utc": "2026-11-30T12:00:00Z",
        "observed_utc": observed,
        "captured_utc": captured,
        "home_xg": home,
        "away_xg": away,
    }
    row.update(overrides)
    return row


class LiveXGSignalContractTests(unittest.TestCase):
    def setUp(self):
        self.first = snap(600, "2026-11-30T12:10:00Z",
                          "2026-11-30T12:10:01Z", 0.2, 0.1)
        self.latest = snap(900, "2026-11-30T12:15:00Z",
                           "2026-11-30T12:15:01Z", 0.6, 0.2)
        self.now = "2026-11-30T12:15:02Z"

    def test_valid_window_is_descriptive_and_disabled(self):
        out = audit_window(self.first, self.latest, self.now)
        self.assertTrue(out["structurally_valid"])
        self.assertAlmostEqual(out["home_xg_delta"], 0.4)
        self.assertAlmostEqual(out["away_xg_delta"], 0.1)
        self.assertAlmostEqual(out["home_xg_per_90_window"], 0.4 * 18)
        self.assertIsNone(out["probabilities"])
        self.assertIsNone(out["ev"])
        self.assertFalse(out["betting_eligible"])
        self.assertEqual(out["status"], "HOLD")

    def test_fixture_mismatch_rejected(self):
        latest = dict(self.latest, fixture_id="other")
        with self.assertRaisesRegex(ValueError, "FIXTURE_MISMATCH"):
            audit_window(self.first, latest, self.now)

    def test_provider_change_rejected(self):
        latest = dict(self.latest, provider_id="provider-b")
        with self.assertRaisesRegex(ValueError, "PROVIDER_CHANGED"):
            audit_window(self.first, latest, self.now)

    def test_model_change_rejected(self):
        latest = dict(self.latest, xg_model_id="model-v2")
        with self.assertRaisesRegex(ValueError, "XG_MODEL_CHANGED"):
            audit_window(self.first, latest, self.now)

    def test_clock_regression_rejected(self):
        latest = dict(self.latest, clock_s=599)
        with self.assertRaisesRegex(ValueError, "CLOCK_NOT_INCREASING"):
            audit_window(self.first, latest, self.now)

    def test_cumulative_xg_regression_rejected(self):
        latest = dict(self.latest, home_xg=0.1)
        with self.assertRaisesRegex(ValueError, "CUMULATIVE_XG_REGRESSION"):
            audit_window(self.first, latest, self.now)

    def test_future_capture_rejected(self):
        latest = dict(self.latest, captured_utc="2026-11-30T12:16:00Z")
        with self.assertRaisesRegex(ValueError, "INVALID_SNAPSHOT_CHRONOLOGY"):
            audit_window(self.first, latest, self.now)

    def test_naive_timestamp_rejected(self):
        latest = dict(self.latest, observed_utc="2026-11-30T12:15:00")
        with self.assertRaisesRegex(ValueError, "NAIVE_OBSERVED_UTC"):
            audit_window(self.first, latest, self.now)

    def test_short_window_rejected(self):
        latest = dict(self.latest, clock_s=650,
                      observed_utc="2026-11-30T12:10:50Z",
                      captured_utc="2026-11-30T12:10:51Z")
        with self.assertRaisesRegex(ValueError, "WINDOW_OUT_OF_RANGE"):
            audit_window(self.first, latest, "2026-11-30T12:10:52Z")

    def test_overlapping_capture_rejected(self):
        # Both observations are individually clock-consistent, but the first
        # snapshot's capture finishes after the second snapshot was observed.
        first = dict(self.first, captured_utc="2026-11-30T12:15:01Z")
        latest = dict(self.latest, observed_utc="2026-11-30T12:15:00Z",
                      captured_utc="2026-11-30T12:15:02Z")
        with self.assertRaisesRegex(ValueError, "OVERLAPPING_CAPTURE_WINDOW"):
            audit_window(first, latest, "2026-11-30T12:15:03Z")

    def test_missing_xg_rejected(self):
        latest = dict(self.latest)
        del latest["home_xg"]
        with self.assertRaisesRegex(ValueError, "INVALID_HOME_XG"):
            audit_window(self.first, latest, self.now)

    def test_boolean_xg_rejected(self):
        latest = dict(self.latest, home_xg=True)
        with self.assertRaisesRegex(ValueError, "INVALID_HOME_XG"):
            audit_window(self.first, latest, self.now)


if __name__ == "__main__":
    unittest.main()
