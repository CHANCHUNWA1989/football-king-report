import json
import hashlib
import unittest
from ops.v8_8_openligadb_snapshot import normalize
from ops.v8_8_two_raw_sources import compare_raw_sources

def sample():
    return json.dumps({"matchID":83246,"matchIsFinished":True,
                       "team1":{"teamId":1,"teamName":"A"},
                       "team2":{"teamId":2,"teamName":"B"},
                       "matchResults":[{"resultTypeID":2,"pointsTeam1":1,"pointsTeam2":0}]}).encode()
def other():
    return {"schema":"football-king-v8-8-single-source-result-v1",
            "source":"publisher2","source_url":"https://other.example.org/match/83246",
            "source_sha256":hashlib.sha256(b"second").hexdigest(),"collected_utc":"2026-11-30T12:00:00+00:00",
            "home":"A","away":"B","full_time_score":[1,0],
            "league_shortcut":None,"kickoff_utc_claim":None}

class TwoRawTests(unittest.TestCase):
    def test_second_source_requires_parser(self):
        raw=sample()
        r=compare_raw_sources(raw,normalize(raw,"2026-11-30T12:00:00Z"),b"second",other())
        self.assertTrue(r["first_raw_integrity_verified"])
        self.assertFalse(r["both_raw_integrity_verified"])
        self.assertIn("SECOND_PARSER_UNAVAILABLE",r["reasons"])
        self.assertEqual(r["authenticated_samples"],0)
    def test_first_tampered_bytes(self):
        raw=sample()
        r=compare_raw_sources(raw+b" ",normalize(raw,"2026-11-30T12:00:00Z"),b"second",other())
        self.assertIn("FIRST_RAW_DIGEST_MISMATCH",r["reasons"])
    def test_second_tampered_digest(self):
        raw=sample()
        bad=other()
        bad["source_sha256"]="a"*64
        r=compare_raw_sources(raw,normalize(raw,"2026-11-30T12:00:00Z"),b"second",bad)
        self.assertIn("SECOND_RAW_DIGEST_MISMATCH",r["reasons"])
    def test_empty_raw_rejected(self):
        raw=sample()
        r=compare_raw_sources(b"",normalize(raw,"2026-11-30T12:00:00Z"),b"second",other())
        self.assertIn("FIRST_RAW_BYTES_INVALID",r["reasons"])
