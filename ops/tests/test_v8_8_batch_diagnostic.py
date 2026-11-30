import base64
import hashlib
import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from ops.v8_8_batch_diagnostic import inspect_manifest

class BatchDiagnosticTests(unittest.TestCase):
    def test_empty_manifest_is_hold(self):
        x = inspect_manifest({"schema": "football-king-v8-8-batch-manifest-v1", "batches": []})
        self.assertEqual(x["status"], "HOLD")
        self.assertEqual(x["authenticated_samples"], 0)

    def test_duplicate_archive_observation_cannot_count_twice(self):
        row = {"league": "test", "event_id": "1", "home": "A", "away": "B",
               "kickoff_utc": "2026-11-30T18:00:00Z", "prediction_utc": "2026-11-30T12:00:00Z"}
        raw = json.dumps({"predictions": [row], "predictions_count": 1}).encode()
        item = {"archive_base64": base64.b64encode(raw).decode(),
                "expected_sha256": hashlib.sha256(raw).hexdigest(),
                "claims": [{"identity": row, "evidence": {}}]}
        x = inspect_manifest({"schema": "football-king-v8-8-batch-manifest-v1", "batches": [item, item]})
        self.assertEqual(x["distinct_exact_fixture_count"], 1)
        self.assertEqual(x["repeated_observation_count"], 1)
        self.assertEqual(x["authenticated_samples"], 0)

    def test_invalid_base64_rejected(self):
        with self.assertRaises(ValueError):
            inspect_manifest({"schema": "football-king-v8-8-batch-manifest-v1",
                              "batches": [{"archive_base64": "!!", "expected_sha256": "x", "claims": []}]})

    def test_rejects_oversized_batch_count(self):
        with self.assertRaises(ValueError):
            inspect_manifest({"schema": "football-king-v8-8-batch-manifest-v1", "batches": [{}] * 33})
