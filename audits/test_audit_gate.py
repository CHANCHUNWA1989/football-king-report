import unittest
from audit_gate import validate

BASE = {"system": "research", "commit_sha": "a"*40,
        "ci_run_url": "https://github.com/example/repo/actions/runs/123",
        "ci_conclusion": "success", "evidence_status": "PASS",
        "production_enabled": False}

class GateTests(unittest.TestCase):
    def test_valid_receipt(self):
        self.assertTrue(validate(BASE)[0])
    def test_missing_evidence(self):
        self.assertFalse(validate({**BASE, "evidence_status": "UNKNOWN"})[0])
    def test_ci_failure(self):
        self.assertFalse(validate({**BASE, "ci_conclusion": "failure"})[0])
    def test_production_enabled(self):
        self.assertFalse(validate({**BASE, "production_enabled": True})[0])
    def test_production_missing(self):
        self.assertFalse(validate({k:v for k,v in BASE.items() if k!="production_enabled"})[0])
    def test_bad_sha(self):
        self.assertFalse(validate({**BASE, "commit_sha": "short"})[0])
    def test_missing_field(self):
        self.assertFalse(validate({"system": "x"})[0])
    def test_github_domain_spoof(self):
        self.assertFalse(validate({**BASE, "ci_run_url": "https://github.com.evil.test/example/repo/actions/runs/123"})[0])
    def test_url_credentials(self):
        self.assertFalse(validate({**BASE, "ci_run_url": "https://user@github.com/example/repo/actions/runs/123"})[0])
    def test_url_query(self):
        self.assertFalse(validate({**BASE, "ci_run_url": BASE["ci_run_url"]+"?fake=1"})[0])
    def test_url_fragment(self):
        self.assertFalse(validate({**BASE, "ci_run_url": BASE["ci_run_url"]+"#fragment"})[0])
    def test_wrong_url_path(self):
        self.assertFalse(validate({**BASE, "ci_run_url": "https://github.com/example/repo/issues/123"})[0])
    def test_non_boolean_production(self):
        self.assertFalse(validate({**BASE, "production_enabled": 0})[0])
    def test_non_string_url(self):
        self.assertFalse(validate({**BASE, "ci_run_url": 123})[0])

if __name__ == "__main__":
    unittest.main()
