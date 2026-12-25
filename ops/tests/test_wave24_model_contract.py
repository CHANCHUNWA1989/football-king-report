from dataclasses import replace
from datetime import datetime, timedelta, timezone
import unittest

from ops.wave24_model_contract import MODELS, Forecast, compare_contract


class ContractTests(unittest.TestCase):
    def setUp(self):
        k = datetime(2026, 1, 1, tzinfo=timezone.utc)
        self.rows = [Forecast("fixture", m, k, k-timedelta(hours=2),
                              k-timedelta(hours=1), k-timedelta(hours=3),
                              (.5, .25, .25)) for m in sorted(MODELS)]

    def test_valid(self):
        result = compare_contract(self.rows)
        self.assertEqual(result["production_recommendations"], "DISABLED")
        self.assertFalse(result["promotion_eligible"])
        self.assertFalse(result["source_authenticated"])

    def test_missing_and_duplicate(self):
        for rows in (self.rows[:-1], self.rows[:-1]+self.rows[:1]):
            with self.assertRaises(ValueError):
                compare_contract(rows)

    def test_invalid_metadata(self):
        r = self.rows[0]
        for changes in ({"fixture_id": "other"}, {"cutoff": r.cutoff-timedelta(minutes=1)},
                        {"captured": r.kickoff}, {"training_available_until": r.captured},
                        {"kickoff": r.kickoff.replace(tzinfo=None)}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                compare_contract([replace(r, **changes)]+self.rows[1:])

    def test_invalid_probabilities(self):
        for p in ((float("nan"), .5, .5), (True, 0, 0), (.1, .1, .1),
                  (-.1, .5, .6), (float("inf"), 0, 0)):
            with self.subTest(p=p), self.assertRaises(ValueError):
                compare_contract([replace(self.rows[0], probabilities=p)]+self.rows[1:])
