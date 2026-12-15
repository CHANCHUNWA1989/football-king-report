import unittest
import json
import subprocess
import sys
import tempfile
from pathlib import Path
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
    def test_hong_kong_timestamp(self):
        r=report(self.market,self.collection,NOW)
        self.assertEqual(r["checked_at_hkt"], "2026-11-30T18:00:00+08:00")
        self.assertEqual(r["checked_at_utc"], "2026-11-30T10:00:00+00:00")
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
    def test_cli_writes_read_only_receipt(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            market = root / "market.json"
            collection = root / "collection.json"
            receipt = root / "nested" / "receipt.json"
            market.write_text(json.dumps(self.market), encoding="utf-8")
            collection.write_text(json.dumps(self.collection), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(Path(__file__).with_name("market_blocker_report.py")),
                 "--market", str(market), "--collection", str(collection),
                 "--output", str(receipt)],
                capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(receipt.read_text(encoding="utf-8"))
            self.assertEqual(payload["research_gate"], "HOLD")
            self.assertEqual(payload["production_recommendations"], "DISABLED")
            self.assertEqual(json.loads(result.stdout), payload)
    def test_collector_success_not_market_success(self):
        self.assertTrue(report(self.market,self.collection,NOW)["collector_success_does_not_imply_fresh_market"])
if __name__=="__main__":
    unittest.main()
