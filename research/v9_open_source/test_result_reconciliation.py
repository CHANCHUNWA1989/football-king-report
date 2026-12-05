import unittest
from result_reconciliation import reconcile_results


def record(source, home=2, away=1):
    return {"fixture_id": "synthetic-fixture", "source_id": source,
            "source_url": "https://example.org/" + source,
            "status": "final", "home_goals": home, "away_goals": away}


class ResultTests(unittest.TestCase):
    def test_agree(self):
        result = reconcile_results(record("a"), record("b"))
        self.assertEqual(result["outcome"], 0)
        self.assertFalse(result["external_source_authenticated"])
        self.assertFalse(result["promotion_eligible"])

    def test_disagree(self):
        with self.assertRaises(ValueError):
            reconcile_results(record("a"), record("b", away=2))

    def test_same_source(self):
        with self.assertRaises(ValueError):
            reconcile_results(record("a"), record("a"))

    def test_not_final(self):
        a = record("a")
        a["status"] = "live"
        with self.assertRaises(ValueError):
            reconcile_results(a, record("b"))

    def test_invalid_score(self):
        with self.assertRaises(ValueError):
            reconcile_results(record("a", home=True), record("b"))

    def test_draw_and_away(self):
        self.assertEqual(reconcile_results(record("a", 1, 1), record("b", 1, 1))["outcome"], 1)
        self.assertEqual(reconcile_results(record("a", 0, 1), record("b", 0, 1))["outcome"], 2)


if __name__ == "__main__":
    unittest.main()
