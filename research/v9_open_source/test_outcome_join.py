import unittest
from datetime import datetime, timezone
from paired_evaluation import Prediction
from outcome_join import attach_verified_outcome


def prediction(outcome=0):
    return Prediction("fixture-1", datetime(2026, 11, 30, 18, tzinfo=timezone.utc),
                      datetime(2026, 11, 30, 15, tzinfo=timezone.utc), (.5, .3, .2), outcome)


def result(source, fixture="fixture-1", home=2, away=1):
    return {"fixture_id": fixture, "source_id": source,
            "source_url": "https://example.org/" + source,
            "status": "final", "home_goals": home, "away_goals": away}


class OutcomeJoinTests(unittest.TestCase):
    def test_join(self):
        r = attach_verified_outcome(prediction(), result("a"), result("b"))
        self.assertFalse(r["promotion_eligible"])

    def test_wrong_fixture(self):
        with self.assertRaises(ValueError):
            attach_verified_outcome(prediction(), result("a", "other"), result("b", "other"))

    def test_wrong_outcome(self):
        with self.assertRaises(ValueError):
            attach_verified_outcome(prediction(1), result("a"), result("b"))

    def test_disagreement(self):
        with self.assertRaises(ValueError):
            attach_verified_outcome(prediction(), result("a"), result("b", away=2))


if __name__ == "__main__":
    unittest.main()
