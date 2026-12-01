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

    def test_mismatched_match_id(self):
        a=receipt("one","a.example.org","a")
        b=receipt("two","b.example.org","b")
        a["match_id"]=42
        b["match_id"]=43
        self.assertIn("FIXTURE_MATCH_ID_MISMATCH",compare(a,b)["reasons"])
    def test_invalid_collection_clock(self):
        a=receipt("one","a.example.org","a")
        a["collected_utc"]="not-a-date"
        self.assertIn("INVALID_RECEIPT",compare(a,receipt("two","b.example.org","b"))["reasons"])
    def test_collection_before_kickoff(self):
        a=receipt("one","a.example.org","a")
        a["collected_utc"]="2026-11-29T12:00:00Z"
        self.assertIn("INVALID_RECEIPT",compare(a,receipt("two","b.example.org","b"))["reasons"])
    def test_non_utc_clock(self):
        a=receipt("one","a.example.org","a")
        a["collected_utc"]="2026-11-30T20:00:00+08:00"
        self.assertIn("INVALID_RECEIPT",compare(a,receipt("two","b.example.org","b"))["reasons"])

    def test_trailing_dot_host_alias_is_not_independent(self):
        a = receipt("one", "a.example.org", "a")
        b = receipt("two", "a.example.org.", "b")
        self.assertIn("SAME_SOURCE_HOST", compare(a, b)["reasons"])

    def test_explicit_https_default_port_is_same_host(self):
        a = receipt("one", "a.example.org", "a")
        b = receipt("two", "a.example.org:443", "b")
        self.assertIn("SAME_SOURCE_HOST", compare(a, b)["reasons"])

    def test_nonstandard_port_rejected(self):
        a = receipt("one", "a.example.org:8443", "a")
        self.assertIn("INVALID_RECEIPT", compare(a, receipt("two", "b.example.org", "b"))["reasons"])

    def test_malformed_port_rejected(self):
        a = receipt("one", "a.example.org:invalid", "a")
        self.assertIn("INVALID_RECEIPT", compare(a, receipt("two", "b.example.org", "b"))["reasons"])
