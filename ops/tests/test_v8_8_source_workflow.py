import unittest
from pathlib import Path

class WorkflowSafetyTests(unittest.TestCase):
    def test_single_source_artifact_is_not_deployed(self):
        text = (Path(__file__).resolve().parents[2] / ".github/workflows/football-king-v8-8-source-snapshot.yml").read_text()
        self.assertIn("workflow_dispatch:", text)
        self.assertIn("permissions:\n  contents: read", text)
        self.assertIn("actions/upload-artifact@v4", text)
        self.assertIn("python -m ops.v8_8_openligadb_fetch", text)
        self.assertNotIn("deploy-pages", text)
        self.assertNotIn("push:", text)
