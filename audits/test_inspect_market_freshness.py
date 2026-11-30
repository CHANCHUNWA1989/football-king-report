import unittest
from datetime import datetime, timezone, timedelta
from inspect_market_freshness import inspect

NOW = datetime(2026, 11, 30, tzinfo=timezone.utc)
def stamp(hours):
    return (NOW-timedelta(hours=hours)).isoformat()
MARKET = {"as_of_utc": stamp(1), "production_recommendations":"DISABLED",
          "missing_markets":[], "handicap_and_totals_verified":True}
COLLECTION = {"as_of_utc":stamp(1), "production_recommendations":"DISABLED",
              "collection_status":"READY", "collection_reason":None}
class Tests(unittest.TestCase):
    def test_fresh_research_input_not_production(self):
        result=inspect(MARKET,COLLECTION,NOW)
        self.assertEqual(result["status"],"RESEARCH_INPUT_CHECK_PASSED")
        self.assertEqual(result["production_recommendations"],"DISABLED")
    def test_stale_market(self):
        self.assertIn("MARKET_SNAPSHOT_STALE",inspect({**MARKET,"as_of_utc":stamp(240)},COLLECTION,NOW)["reasons"])
    def test_quota_guard(self):
        self.assertIn("FREE_QUOTA_GUARD",inspect(MARKET,{**COLLECTION,"collection_reason":"FREE_QUOTA_GUARD"},NOW)["reasons"])
    def test_incomplete_handicap(self):
        self.assertIn("HANDICAP_TOTALS_UNVERIFIED",inspect({**MARKET,"handicap_and_totals_verified":False},COLLECTION,NOW)["reasons"])
    def test_older_than_collection(self):
        self.assertIn("MARKET_OLDER_THAN_COLLECTION",inspect({**MARKET,"as_of_utc":stamp(3)},COLLECTION,NOW)["reasons"])
    def test_future_timestamp(self):
        self.assertIn("MARKET_SNAPSHOT_STALE",inspect({**MARKET,"as_of_utc":stamp(-1)},COLLECTION,NOW)["reasons"])
    def test_naive_timestamp(self):
        self.assertIn("INVALID_TIMESTAMP",inspect({**MARKET,"as_of_utc":"2026-11-30T00:00:00"},COLLECTION,NOW)["reasons"])
if __name__ == "__main__":
    unittest.main()
