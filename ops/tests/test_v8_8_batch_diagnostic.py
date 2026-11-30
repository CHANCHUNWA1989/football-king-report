import base64
import hashlib
import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from ops.v8_8_batch_diagnostic import inspect_manifest, _unique, _reject_constant, _source_locator_issues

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
        self.assertEqual(x["distinct_archive_digest_count"], 1)
        self.assertEqual(x["repeated_archive_digest_count"], 1)
        self.assertGreaterEqual(x["review_queue_count"], 2)
        self.assertEqual(sum(x["review_priority_counts"].values()), x["review_queue_count"])
        self.assertEqual(sum("REPEATED_FIXTURE_OBSERVATION" in q["reasons"] for q in x["review_queue"]), 2)
        self.assertEqual(x["authenticated_samples"], 0)

    def test_duplicate_reason_histogram_is_diagnostic_only(self):
        row = {"league": "test", "event_id": "1", "home": "A", "away": "B",
               "kickoff_utc": "2026-11-30T18:00:00Z", "prediction_utc": "2026-11-30T12:00:00Z"}
        raw = json.dumps({"predictions": [row], "predictions_count": 1}).encode()
        item = {"archive_base64": base64.b64encode(raw).decode(),
                "expected_sha256": hashlib.sha256(raw).hexdigest(),
                "claims": [{"identity": row, "evidence": {}}]}
        x = inspect_manifest({"schema": "football-king-v8-8-batch-manifest-v1", "batches": [item, item]})
        self.assertEqual(x["reason_observation_counts"]["REPEATED_FIXTURE_OBSERVATION"], 2)
        self.assertTrue(x["candidate_counts_are_not_authenticated"])

    def test_unexpected_manifest_fields_rejected(self):
        with self.assertRaises(ValueError):
            inspect_manifest({"schema": "football-king-v8-8-batch-manifest-v1", "batches": [], "production_authorized": True})

    def test_oversized_encoded_archive_rejected(self):
        with self.assertRaises(ValueError):
            inspect_manifest({"schema": "football-king-v8-8-batch-manifest-v1",
                              "batches": [{"archive_base64": "A" * 23000000,
                                           "expected_sha256": "0" * 64, "claims": []}]})

    def test_same_digest_does_not_authenticate_distinct_claims(self):
        row = {"league": "test", "event_id": "1", "home": "A", "away": "B",
               "kickoff_utc": "2026-11-30T18:00:00Z", "prediction_utc": "2026-11-30T12:00:00Z"}
        raw = json.dumps({"predictions": [row], "predictions_count": 1}).encode()
        item = {"archive_base64": base64.b64encode(raw).decode(),
                "expected_sha256": hashlib.sha256(raw).hexdigest(),
                "claims": [{"identity": row, "evidence": {}}]}
        x = inspect_manifest({"schema": "football-king-v8-8-batch-manifest-v1", "batches": [item, item]})
        self.assertEqual(x["authenticated_samples"], 0)
        self.assertEqual(x["repeated_archive_digest_count"], 1)

    def test_review_queue_does_not_claim_verified_evidence(self):
        x = inspect_manifest({"schema": "football-king-v8-8-batch-manifest-v1", "batches": []})
        self.assertEqual(x["review_queue"], [])
        self.assertEqual(x["authenticated_samples"], 0)
        self.assertTrue(x["requires_independent_source_attestation"])
        self.assertFalse(x["independent_requirements_verified"])
        self.assertEqual(len(x["review_requirements"]), 5)

    def test_priority_counts_match_queue(self):
        x = inspect_manifest({"schema": "football-king-v8-8-batch-manifest-v1", "batches": []})
        self.assertEqual(x["review_priority_counts"], {})
        self.assertEqual(x["review_queue_count"], 0)

    def test_same_source_host_cannot_claim_independence(self):
        claim = {"evidence": {"results": [
            {"source_url": "https://results.example.org/one"},
            {"source_url": "https://results.example.org/two"}]}}
        self.assertIn("SAME_SOURCE_HOST_NOT_INDEPENDENT", _source_locator_issues(claim))

    def test_non_https_or_credentials_are_rejected(self):
        claim = {"evidence": {"results": [
            {"source_url": "http://results.example.org/one"},
            {"source_url": "https://user:pass@other.example.org/two"}]}}
        issues = _source_locator_issues(claim)
        self.assertIn("INVALID_SOURCE_URL_0", issues)
        self.assertIn("INVALID_SOURCE_URL_1", issues)

    def test_different_hosts_do_not_establish_independence(self):
        claim = {"evidence": {"results": [
            {"source_url": "https://a.example.org/one"},
            {"source_url": "https://b.example.org/two"}]}}
        self.assertEqual(_source_locator_issues(claim), [])

    def test_invalid_digest_rejected(self):
        with self.assertRaises(ValueError):
            inspect_manifest({"schema": "football-king-v8-8-batch-manifest-v1",
                              "batches": [{"archive_base64": "", "expected_sha256": "not-a-sha", "claims": []}]})

    def test_invalid_base64_rejected(self):
        with self.assertRaises(ValueError):
            inspect_manifest({"schema": "football-king-v8-8-batch-manifest-v1",
                              "batches": [{"archive_base64": "!!", "expected_sha256": "x", "claims": []}]})

    def test_duplicate_json_manifest_keys_rejected(self):
        with self.assertRaises(ValueError):
            json.loads('{"batches":[],"batches":[]}', object_pairs_hook=_unique)

    def test_nonfinite_manifest_number_rejected(self):
        with self.assertRaises(ValueError):
            json.loads('{"x":NaN}', parse_constant=_reject_constant)

    def test_rejects_oversized_batch_count(self):
        with self.assertRaises(ValueError):
            inspect_manifest({"schema": "football-king-v8-8-batch-manifest-v1", "batches": [{}] * 33})
