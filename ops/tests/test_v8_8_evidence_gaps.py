import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from v8_8_evidence_gaps import build, publish

class EvidenceGapTests(unittest.TestCase):
    def test_empty_inputs_fail_closed(self):
        x = build({})
        self.assertEqual(x["authenticated_samples"], 0)
        self.assertEqual(x["status"], "HOLD")
        self.assertEqual(len(x["missing_documents"]), 4)

    def test_source_and_market_gaps(self):
        x = build({"production_gate": {"authenticated_forward_admission_implemented": False, "authenticated_forward_samples": 0},
                   "free_source_failover": {"status": "NO_VERIFIED_SCHEDULE_SOURCE"},
                   "research_selections": {"market_prices_are_not_executable": True, "model_is_uncalibrated": True},
                   "status": {}})
        self.assertIn("NO_VERIFIED_SCHEDULE_SOURCE", x["blocker_counts"])
        self.assertEqual(x["production_recommendations"], "DISABLED")

    def test_unimplemented_admission_is_explicit_blocker(self):
        x = build({"production_gate": {"authenticated_forward_admission_implemented": False, "authenticated_forward_samples": 0}})
        self.assertIn("AUTHENTICATED_ADMISSION_NOT_ESTABLISHED", x["blocker_counts"])

    def test_nonexecutable_market_is_reported_as_gap(self):
        x = build({"research_selections": {"market_prices_are_not_executable": True, "model_is_uncalibrated": True}})
        self.assertIn("EXECUTABLE_MARKET_PROVENANCE_UNVERIFIED", x["blocker_counts"])
        self.assertIn("MODEL_CALIBRATION_PROVENANCE_UNVERIFIED", x["blocker_counts"])

    def test_fake_authenticated_count_is_flagged_not_counted(self):
        x = build({"production_gate": {"authenticated_forward_admission_implemented": True, "authenticated_forward_samples": 300}})
        self.assertIn("UNVERIFIED_AUTHENTICATED_SAMPLE_CLAIM", x["blocker_counts"])
        self.assertEqual(x["authenticated_samples"], 0)

    def test_publish_missing_inputs_still_writes_hold(self):
        with tempfile.TemporaryDirectory() as d:
            x = publish(d)
            self.assertEqual(x["status"], "HOLD")
            self.assertTrue((Path(d) / "v8_8_evidence_gaps.json").exists())

if __name__ == "__main__":
    unittest.main()
