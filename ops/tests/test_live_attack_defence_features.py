import unittest

from ops.live_attack_defence_features import extract_window


KICKOFF = "2026-11-30T12:00:00Z"
NOW = "2026-11-30T12:20:02Z"


def event(event_id, team, kind, clock, observed, *, xg=None,
          provider="provider-a", captured=None, fixture="match-001"):
    return {
        "event_id": event_id,
        "fixture_id": fixture,
        "provider_id": provider,
        "team_id": team,
        "event_type": kind,
        "clock_s": clock,
        "observed_utc": observed,
        "captured_utc": captured or observed,
        "xg": xg,
    }


class AttackDefenceFeatureTests(unittest.TestCase):
    def setUp(self):
        self.events = [
            event("e1", "home", "BOX_ENTRY", 610, "2026-11-30T12:10:10Z"),
            event("e2", "home", "SHOT_ON_TARGET", 620, "2026-11-30T12:10:20Z", xg=0.3),
            event("e3", "away", "CLEARANCE", 630, "2026-11-30T12:10:30Z"),
            event("e4", "away", "HIGH_REGAIN", 640, "2026-11-30T12:10:40Z"),
            event("e5", "away", "GOAL", 650, "2026-11-30T12:10:50Z", xg=0.2),
            event("e6", "home", "PRESSURE", 660, "2026-11-30T12:11:00Z"),
        ]

    def run_extract(self, events=None):
        return extract_window(
            fixture_id="match-001",
            home_team_id="home",
            away_team_id="away",
            kickoff_utc=KICKOFF,
            window_start_s=600,
            window_end_s=900,
            events=self.events if events is None else events,
            now_utc=NOW,
        )

    def test_counts_rates_and_xg_coverage(self):
        out = self.run_extract()
        home = out["teams"]["home"]
        away = out["teams"]["away"]
        self.assertEqual(home["attack"]["shots"], 1)
        self.assertEqual(home["attack"]["shots_on_target"], 1)
        self.assertEqual(home["attack"]["box_entries"], 1)
        self.assertAlmostEqual(home["known_shot_xg_sum"], 0.3)
        self.assertEqual(home["shots_with_xg"], 1)
        self.assertEqual(away["attack"]["goals"], 1)
        self.assertEqual(away["defence"]["clearances"], 1)
        self.assertEqual(away["attack"]["high_regains"], 1)
        self.assertAlmostEqual(home["attack_event_rate_per_5m"]["shots"], 1.0)
        self.assertIsNone(out["goal_probabilities"])
        self.assertIsNone(out["ev"])
        self.assertFalse(out["betting_eligible"])
        self.assertEqual(out["status"], "HOLD")

    def test_missing_shot_xg_is_counted_but_not_imputed(self):
        rows = [event("s1", "home", "SHOT", 700, "2026-11-30T12:11:40Z")]
        out = self.run_extract(rows)
        home = out["teams"]["home"]
        self.assertEqual(home["attack"]["shots"], 1)
        self.assertEqual(home["shots_without_xg"], 1)
        self.assertEqual(home["known_shot_xg_sum"], 0.0)

    def test_duplicate_event_rejected(self):
        rows = self.events + [dict(self.events[0])]
        with self.assertRaisesRegex(ValueError, "DUPLICATE_EVENT_ID"):
            self.run_extract(rows)

    def test_fixture_mismatch_rejected(self):
        rows = [dict(self.events[0], fixture_id="other")]
        with self.assertRaisesRegex(ValueError, "FIXTURE_MISMATCH"):
            self.run_extract(rows)

    def test_unknown_team_rejected(self):
        rows = [dict(self.events[0], team_id="third")]
        with self.assertRaisesRegex(ValueError, "UNKNOWN_TEAM"):
            self.run_extract(rows)

    def test_unknown_event_type_rejected(self):
        rows = [dict(self.events[0], event_type="VIBE")]
        with self.assertRaisesRegex(ValueError, "UNKNOWN_EVENT_TYPE"):
            self.run_extract(rows)

    def test_non_shot_xg_rejected(self):
        rows = [dict(self.events[0], xg=0.4)]
        with self.assertRaisesRegex(ValueError, "XG_ON_NON_SHOT_EVENT"):
            self.run_extract(rows)

    def test_invalid_shot_xg_rejected(self):
        rows = [event("s1", "home", "SHOT", 700,
                      "2026-11-30T12:11:40Z", xg=1.4)]
        with self.assertRaisesRegex(ValueError, "INVALID_SHOT_XG"):
            self.run_extract(rows)

    def test_duplicate_provider_mix_rejected(self):
        rows = [self.events[0], dict(self.events[1], provider_id="provider-b")]
        with self.assertRaisesRegex(ValueError, "MIXED_EVENT_PROVIDERS"):
            self.run_extract(rows)

    def test_clock_regression_rejected(self):
        rows = [self.events[1], self.events[0]]
        with self.assertRaisesRegex(ValueError, "EVENT_CLOCK_REGRESSION"):
            self.run_extract(rows)

    def test_event_outside_window_rejected(self):
        rows = [dict(self.events[0], clock_s=500)]
        with self.assertRaisesRegex(ValueError, "EVENT_OUTSIDE_WINDOW"):
            self.run_extract(rows)

    def test_future_capture_rejected(self):
        rows = [dict(self.events[0], captured_utc="2026-11-30T12:30:00Z")]
        with self.assertRaisesRegex(ValueError, "INVALID_EVENT_CHRONOLOGY"):
            self.run_extract(rows)

    def test_event_clock_wall_time_guard(self):
        # Clock remains inside the selected window, but exceeds elapsed
        # wall-clock time since kickoff at the provider observation timestamp.
        rows = [dict(self.events[0], clock_s=850,
                     observed_utc="2026-11-30T12:10:00Z",
                     captured_utc="2026-11-30T12:10:01Z")]
        with self.assertRaisesRegex(ValueError, "EVENT_CLOCK_EXCEEDS_WALL_TIME"):
            self.run_extract(rows)

    def test_event_limit_rejected(self):
        rows = [dict(self.events[0], event_id=f"e{i}") for i in range(501)]
        with self.assertRaisesRegex(ValueError, "INVALID_EVENT_BATCH"):
            self.run_extract(rows)


if __name__ == "__main__":
    unittest.main()
