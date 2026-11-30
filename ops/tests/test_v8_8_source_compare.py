import unittest
from ops.v8_8_source_compare import compare

def receipt(source, host, digest, score=None):
    return {"schema":"football-king-v8-8-single-source-result-v1",
            "source":source,"source_url":"https://"+host+"/match/42",
            "source_sha256":digest*64,"collected_utc":"2026-11-30T12:00:00+00:00",
            "league_shortcut":"bl1","kickoff_utc_claim":"2026-11-29T14:30:00Z",
            "home":"A","away":"B","full_time_score":score or [1,0]}

class SourceComparisonTests(unittest.TestCase):
    def test_agreement_never_certifies(self):
        r=compare(receipt("one","a.example.org","a"),receipt("two","b.example.org","b"))
        self.assertTrue(r["self_reported_sources_agree"])
        self.assertFalse(r["independent_source_authentication"])
        self.assertEqual(r["authenticated_samples"],0)
        self.assertEqual(r["status"],"HOLD")
    def test_score_conflict(self):
        r=compare(receipt("one","a.example.org","a"),receipt("two","b.example.org","b",[0,1]))
        self.assertIn("FULL_TIME_SCORE_CONFLICT",r["reasons"])
    def test_same_host_and_source(self):
        r=compare(receipt("one","a.example.org","a"),receipt("one","a.example.org","b"))
        self.assertIn("SAME_SOURCE_HOST",r["reasons"])
        self.assertIn("SAME_DECLARED_SOURCE",r["reasons"])
    def test_reused_digest(self):
        r=compare(receipt("one","a.example.org","a"),receipt("two","b.example.org","a"))
        self.assertIn("REUSED_RAW_SOURCE_DIGEST",r["reasons"])
    def test_invalid_receipt(self):
        r=compare({},receipt("two","b.example.org","b"))
        self.assertEqual(r["reasons"],["INVALID_RECEIPT"])
