import unittest
from audit_gate import validate

BASE = {"system":"research", "commit_sha":"a"*40,
        "ci_run_url":"https://github.com/example/repo/actions/runs/123",
        "ci_conclusion":"success", "evidence_status":"PASS",
        "production_enabled":False}
class GateTests(unittest.TestCase):
    def test_valid_offline_receipt(self):
        self.assertTrue(validate(BASE)[0])
    def test_missing_evidence(self):
        self.assertFalse(validate({**BASE,"evidence_status":"UNKNOWN"})[0])
    def test_ci_failure(self):
        self.assertFalse(validate({**BASE,"ci_conclusion":"failure"})[0])
    def test_no_production_enablement(self):
        self.assertFalse(validate({**BASE,"production_enabled":True})[0])
    def test_bad_sha(self):
        self.assertFalse(validate({**BASE,"commit_sha":"short"})[0])
    def test_missing_field(self):
        self.assertFalse(validate({"system":"x"})[0])
if __name__ == "__main__":
    unittest.main()
