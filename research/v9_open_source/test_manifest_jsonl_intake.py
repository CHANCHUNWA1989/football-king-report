import json
import tempfile
import unittest
from pathlib import Path
from datetime import datetime, timedelta, timezone
from manifest_jsonl_intake import load_manifest_jsonl, evaluate_manifest_jsonl


def synthetic():
    base = datetime(2025, 1, 1, tzinfo=timezone.utc)
    rows = []
    for i in range(70):
        k = base + timedelta(days=i)
        rows.append({"fixture_id": f"test-{i}",
                     "kickoff_utc": k.isoformat(),
                     "captured_utc": (k-timedelta(hours=2)).isoformat(),
                     "baseline_version": "poisson-test",
                     "challenger_version": "dc-test",
                     "baseline_probs": [0.4, 0.3, 0.3],
                     "challenger_probs": [0.45, 0.3, 0.25],
                     "result_available_utc": (k+timedelta(hours=3)).isoformat(),
                     "result_source_a": "test-a", "result_source_b": "test-b",
                     "result_url_a": f"https://example.org/a/{i}",
                     "result_url_b": f"https://example.org/b/{i}",
                     "home_goals": i % 3, "away_goals": (i+1) % 3})
    return rows


class JsonlIntakeTests(unittest.TestCase):
    def test_synthetic_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "data.jsonl"
            path.write_text("\n".join(json.dumps(x) for x in synthetic()), encoding="utf-8")
            r = evaluate_manifest_jsonl(path)
            self.assertGreater(r["walk_forward"]["test_fixture_count"], 0)
            self.assertFalse(r["promotion_eligible"])

    def test_duplicate_fixture(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "data.jsonl"
            x = synthetic()[0]
            path.write_text(json.dumps(x) + "\n" + json.dumps(x), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_manifest_jsonl(path)


if __name__ == "__main__":
    unittest.main()
