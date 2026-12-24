import unittest
from ops.wave24_history_intake import intake

HEADER = b"Date,HomeTeam,AwayTeam,FTHG,FTAG\n"
ROW = b"2025-01-01,A,B,2,1\n"


class HistoryIntakeTests(unittest.TestCase):
    def load(self, raw):
        return intake(raw, source="synthetic", league="test", season="2025")

    def test_valid(self):
        r = self.load(HEADER + ROW)
        self.assertEqual(r["count"], 1)
        self.assertEqual(len(r["sha256"]), 64)
        self.assertFalse(r["availability_verified"])
        self.assertFalse(r["promotion_eligible"])

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            self.load(HEADER + ROW + ROW)

    def test_invalid(self):
        for row in (b"2025-01-01,A,A,2,1\n", b"2025-01-01,A,B,-1,0\n",
                    b"bad,A,B,1,0\n", b"2025-01-01,A,B,1\n", b""):
            with self.subTest(row=row), self.assertRaises(ValueError):
                self.load(HEADER + row)
