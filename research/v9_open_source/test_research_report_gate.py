import json
import tempfile
import unittest
from pathlib import Path
from datetime import datetime, timedelta, timezone
from research_report_gate import build_research_report


class ResearchReportGateTests(unittest.TestCase):
    def test_synthetic_report_remains_hold(self):
        base = datetime(2025, 1, 1, tzinfo=timezone.utc)
        rows = []
        for i in range(70):
            kickoff = base + timedelta(days=i)
            rows.append({
                "fixture_id": f"synthetic-{i}",
                "kickoff_utc": kickoff.isoformat(),
                "captured_utc": (kickoff-timedelta(hours=2)).isoformat(),
                "baseline_version": "poisson-synthetic",
                "challenger_version": "dc-synthetic",
                "baseline_probs": [0.4, 0.3, 0.3],
                "challenger_probs": [0.45, 0.3, 0.25],
                "result_available_utc": (kickoff+timedelta(hours=3)).isoformat(),
                "result_source_a": "synthetic-a", "result_source_b": "synthetic-b",
                "result_url_a": f"https://example.org/a/{i}",
                "result_url_b": f"https://example.org/b/{i}",
                "home_goals": i % 3, "away_goals": (i+1) % 3,
            })
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "synthetic.jsonl"
            path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
            report = build_research_report(path)
            self.assertEqual(report["production_gate"], "HOLD/DISABLED")
            self.assertEqual(report["verified_real_fixture_count"], 0)
            self.assertIsNone(report["certified_accuracy"])
            self.assertGreater(report["walk_forward"]["test_fixture_count"], 0)


if __name__ == "__main__":
    unittest.main()
