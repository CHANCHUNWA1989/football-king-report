import unittest
from datetime import datetime, timezone, timedelta
from market_blocker_report import report

NOW = datetime(2026, 11, 30, 10, tzinfo=timezone.utc)
def ts(hours):
    return (NOW - timedelta(hours=hours)).isoformat()
class Tests(unittest.TestCase):
    def setUp(self):
        self.market = {"as_of_utc":ts(240),"event_count":108,"missing_markets":["totals"],"handicap_and_totals_verified":False}
        self.collection = {"as_of_utc":ts(1),"collection_status":"HOLD","collection_reason":"FREE_QUOTA_GUARD",
                           "quota":{"used":359,"remaining":141,"last":0},"production_recommendations":"DISABLED"}
    def test_distinct_ages(self):
        r=report(self.market,self.collection,NOW)
        self.assertEqual(r["market_age_hours"],240)
        self.assertEqual(r["collection_status_age_hours"],1)
    def test_quota_hold_is_explicit(self):
        r=report(self.market,self.collection,NOW)
        self.assertIn("FREE_QUOTA_GUARD",r["blockers"])
        self.assertEqual(r["quota_last"],0)
    def test_never_enables_production(self):
        self.assertEqual(report(self.market,self.collection,NOW)["production_recommendations"],"DISABLED")
    def test_malformed_time_is_fail_closed(self):
        self.market["as_of_utc"]="bad"
        r=report(self.market,self.collection,NOW)
        self.assertIsNone(r["market_age_hours"])
        self.assertIn("INVALID_TIMESTAMP",r["blockers"])
    def test_non_mapping_inputs_fail_closed(self):
        r=report(None, [], NOW)
        self.assertEqual(r["research_gate"], "HOLD")
        self.assertIn("INVALID_INPUT", r["blockers"])
        self.assertEqual(r["production_recommendations"], "DISABLED")
    def test_collector_success_not_market_success(self):
        self.assertTrue(report(self.market,self.collection,NOW)["collector_success_does_not_imply_fresh_market"])
if __name__=="__main__":
    unittest.main()
