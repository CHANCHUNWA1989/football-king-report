import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from ops.v8_8_openligadb_snapshot import normalize

def payload():
    return {"matchID": 83246, "matchIsFinished": True, "leagueShortcut": "bl1",
            "matchDateTimeUTC": "2026-11-29T14:30:00Z",
            "team1": {"teamId": 1, "teamName": "Home"},
            "team2": {"teamId": 2, "teamName": "Away"},
            "matchResults": [{"resultTypeID": 1, "pointsTeam1": 0, "pointsTeam2": 0},
                             {"resultTypeID": 2, "pointsTeam1": 2, "pointsTeam2": 1}]}
def check(data):
    return normalize(json.dumps(data).encode(), "2026-11-30T10:00:00Z")

class SnapshotTests(unittest.TestCase):
    def test_normalized_single_source_never_certifies(self):
        r = check(payload())
        self.assertEqual(r["full_time_score"], [2, 1])
        self.assertFalse(r["independently_verified"])
        self.assertEqual(r["authenticated_samples"], 0)
        self.assertEqual(r["status"], "HOLD")

    def test_unfinished_rejected(self):
        d = payload()
        d["matchIsFinished"] = False
        with self.assertRaises(ValueError):
            check(d)

    def test_duplicate_final_result_rejected(self):
        d = payload()
        d["matchResults"].append(d["matchResults"][-1])
        with self.assertRaises(ValueError):
            check(d)

    def test_boolean_score_rejected(self):
        d = payload()
        d["matchResults"][-1]["pointsTeam1"] = True
        with self.assertRaises(ValueError):
            check(d)

    def test_missing_final_result_rejected(self):
        d = payload()
        d["matchResults"] = []
        with self.assertRaises(ValueError):
            check(d)
