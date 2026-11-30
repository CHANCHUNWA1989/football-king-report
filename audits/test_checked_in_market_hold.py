"""Regression: the checked-in historical market must remain HOLD, not a live quote."""
import json
import unittest
from datetime import datetime, timezone
from pathlib import Path
from inspect_market_freshness import inspect

ROOT = Path(__file__).resolve().parents[1]
REFERENCE_TIME = datetime(2026, 11, 30, 9, 0, tzinfo=timezone.utc)

class CheckedInMarketTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.market = json.loads((ROOT / "market/latest.json").read_text(encoding="utf-8"))
        cls.collection = json.loads((ROOT / "market/collection_status.json").read_text(encoding="utf-8"))
    def test_snapshot_is_not_approved_as_fresh(self):
        result = inspect(self.market, self.collection, REFERENCE_TIME)
        self.assertEqual(result["status"], "HOLD")
        self.assertEqual(result["production_recommendations"], "DISABLED")
    def test_snapshot_is_stale(self):
        self.assertIn("MARKET_SNAPSHOT_STALE", inspect(self.market, self.collection, REFERENCE_TIME)["reasons"])
    def test_collection_quota_guard_is_not_bypassed(self):
        self.assertIn("FREE_QUOTA_GUARD", inspect(self.market, self.collection, REFERENCE_TIME)["reasons"])
    def test_handicap_and_totals_are_not_verified(self):
        self.assertIn("HANDICAP_TOTALS_UNVERIFIED", inspect(self.market, self.collection, REFERENCE_TIME)["reasons"])
    def test_market_missing_coverage_is_explicit(self):
        self.assertIn("MARKET_COVERAGE_INCOMPLETE", inspect(self.market, self.collection, REFERENCE_TIME)["reasons"])
if __name__ == "__main__":
    unittest.main()
