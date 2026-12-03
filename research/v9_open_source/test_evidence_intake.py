import json
import tempfile
import unittest
from pathlib import Path
from evidence_intake import evaluate_files, load_snapshots


def sample(model, captured="2026-11-30T17:00:00+00:00"):
    return {"fixture_id": "offline-fixture-1", "kickoff_utc": "2026-11-30T18:00:00+00:00",
            "captured_utc": captured, "outcome": 0, "probs": [0.5, 0.3, 0.2],
            "model_version": model, "source_id": "synthetic-unit-test",
            "evidence_url": "https://example.org/synthetic-test-only"}


class IntakeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def write(self, name, data):
        path = Path(self.tmp.name) / name
        path.write_text(json.dumps(data) + "\n", encoding="utf-8")
        return path

    def test_valid_pair_is_research_only(self):
        a = self.write("a.jsonl", sample("old"))
        b = self.write("b.jsonl", sample("new", "2026-11-30T12:00:00-05:00"))
        result = evaluate_files(a, b, baseline_model="old", challenger_model="new")
        self.assertEqual(result["sample_size"], 1)
        self.assertFalse(result["promotion_eligible"])

    def test_pair_rejects_different_pre_kickoff_capture_times(self):
        a = self.write("a.jsonl", sample("old"))
        b = self.write("b.jsonl", sample("new", "2026-11-30T17:00:01+00:00"))
        with self.assertRaisesRegex(ValueError, "capture cutoff mismatch"):
            evaluate_files(a, b, baseline_model="old", challenger_model="new")

    def test_reject_post_kickoff(self):
        p = self.write("a.jsonl", sample("old", "2026-11-30T19:00:00+00:00"))
        with self.assertRaises(ValueError):
            load_snapshots(p, expected_model="old")

    def test_reject_missing_evidence(self):
        s = sample("old")
        del s["evidence_url"]
        p = self.write("a.jsonl", s)
        with self.assertRaises(ValueError):
            load_snapshots(p, expected_model="old")

    def test_reject_model_mismatch(self):
        p = self.write("a.jsonl", sample("old"))
        with self.assertRaises(ValueError):
            load_snapshots(p, expected_model="new")


if __name__ == "__main__":
    unittest.main()
