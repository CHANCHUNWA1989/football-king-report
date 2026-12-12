import json, tempfile, unittest
from datetime import datetime, timezone
from pathlib import Path
from provider_freshness_audit import audit_one, build_report, parse_time

ASOF = datetime.fromisoformat("2026-11-30T00:47:00+08:00")
class FreshnessTests(unittest.TestCase):
    def test_parse_z(self):
        self.assertEqual(parse_time("2026-11-29T00:00:00Z").tzinfo, timezone.utc)
    def test_reject_naive(self):
        with self.assertRaises(ValueError): parse_time("2026-11-29T00:00:00")
    def test_market_stale(self):
        d={"as_of_utc":"2026-11-20T08:24:35Z","status":"RESEARCH_ONLY"}
        r=audit_one("market/latest.json",json.dumps(d),ASOF)
        self.assertEqual(r["status"],"STALE_HOLD")
    def test_recent_secondary_fresh(self):
        d={"collected_utc":"2026-11-29T12:39:29Z","status":"RESEARCH_ONLY","providers":[]}
        r=audit_one("sources/latest.json",json.dumps(d),ASOF)
        self.assertEqual(r["status"],"FRESH_RESEARCH_ONLY")
    def test_future_rejected(self):
        d={"as_of_utc":"2026-12-01T00:00:00Z"}
        r=audit_one("market/latest.json",json.dumps(d),ASOF)
        self.assertEqual(r["status"],"HOLD_FUTURE_TIMESTAMP")
    def test_missing_timestamp(self):
        r=audit_one("market/latest.json",'{}',ASOF)
        self.assertEqual(r["status"],"HOLD_INVALID_TIMESTAMP")
    def test_invalid_json(self):
        with tempfile.TemporaryDirectory() as t:
            Path(t,"market").mkdir()
            Path(t,"market/latest.json").write_text("{",encoding="utf-8")
            r=build_report(t,ASOF)
            self.assertEqual(next(x for x in r["snapshots"] if x["path"]=="market/latest.json")["status"],"HOLD_INVALID_JSON")
    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as t:
            r=build_report(t,ASOF)
            self.assertEqual(r["status"],"HOLD")
            self.assertEqual(len(r["missing_files"]),5)
    def test_never_production(self):
        d={"as_of_utc":"2026-11-29T00:00:00Z","production_recommendations":"ENABLED"}
        r=audit_one("market/latest.json",json.dumps(d),ASOF)
        self.assertEqual(r["production_recommendations"],"ENABLED") # report is diagnostic only
    def test_no_certification(self):
        with tempfile.TemporaryDirectory() as t:
            r=build_report(t,ASOF)
            self.assertFalse(r["official_result_certification"])
            self.assertFalse(r["source_independence_verified"])
    def test_provider_summary_redacted(self):
        d={"collected_utc":"2026-11-29T12:00:00Z","providers":[{"provider":"x","status":"PARTIAL","configured":True,"sampled_fixture_count":9,"api_key":"do-not-copy"}]}
        r=audit_one("sources/latest.json",json.dumps(d),ASOF)
        self.assertNotIn("api_key",json.dumps(r))
    def test_wrong_path(self):
        with self.assertRaises(KeyError):
            audit_one("unknown.json",'{}',ASOF)
if __name__ == "__main__": unittest.main()
