import json
import unittest
from ops.v8_8_openligadb_snapshot import normalize
from ops.v8_8_raw_source_verify import verify

def fixture():
    return json.dumps({"matchID":83246,"matchIsFinished":True,"leagueShortcut":"bl1",
                       "matchDateTimeUTC":"2026-11-29T14:30:00Z",
                       "team1":{"teamId":1,"teamName":"A"},
                       "team2":{"teamId":2,"teamName":"B"},
                       "matchResults":[{"resultTypeID":2,"pointsTeam1":1,"pointsTeam2":0}]}).encode()

def second():
    return {"schema":"football-king-v8-8-single-source-result-v1",
            "source":"other","source_url":"https://independent.example.org/83246",
            "source_sha256":"b"*64,"collected_utc":"2026-11-30T12:00:00+00:00",
            "league_shortcut":"bl1","kickoff_utc_claim":"2026-11-29T14:30:00Z",
            "home":"A","away":"B","full_time_score":[1,0]}

class RawVerificationTests(unittest.TestCase):
    def test_intact_bytes_not_certified(self):
        raw=fixture()
        result=verify(raw,normalize(raw,"2026-11-30T12:00:00Z"),second())
        self.assertTrue(result["raw_source_integrity_verified"])
        self.assertTrue(result["self_reported_sources_agree"])
        self.assertEqual(result["authenticated_samples"],0)
        self.assertFalse(result["independent_source_authentication"])
    def test_tampered_raw_rejected(self):
        raw=fixture()
        result=verify(raw+b" ",normalize(raw,"2026-11-30T12:00:00Z"),second())
        self.assertIn("RAW_DIGEST_MISMATCH",result["reasons"])
    def test_tampered_receipt_score_rejected(self):
        raw=fixture()
        claim=normalize(raw,"2026-11-30T12:00:00Z")
        claim["full_time_score"]=[2,0]
        result=verify(raw,claim,second())
        self.assertIn("RAW_RECEIPT_FULL_TIME_SCORE_MISMATCH",result["reasons"])
    def test_wrong_match_identity_rejected(self):
        raw=fixture()
        claim=normalize(raw,"2026-11-30T12:00:00Z")
        claim["match_id"]=83248
        result=verify(raw,claim,second())
        self.assertIn("RAW_RECEIPT_MATCH_ID_MISMATCH",result["reasons"])
    def test_oversized_raw_rejected(self):
        result=verify(b"x"*(2*1024*1024+1),{},second())
        self.assertIn("RAW_BYTES_INVALID",result["reasons"])
