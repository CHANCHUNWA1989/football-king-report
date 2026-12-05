import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from provenance_manifest import verify_manifest


class ProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / "snapshot.jsonl").write_text('{"synthetic":true}\n', encoding="utf-8")
        self.digest = hashlib.sha256((self.root / "snapshot.jsonl").read_bytes()).hexdigest()

    def manifest(self, path="snapshot.jsonl", digest=None):
        p = self.root / "manifest.json"
        p.write_text(json.dumps({"files": [{"path": path, "sha256": digest or self.digest}]}))
        return p

    def test_hash_verified_but_not_external_proof(self):
        result = verify_manifest(self.manifest(), self.root)
        self.assertEqual(result["verified_file_count"], 1)
        self.assertFalse(result["external_source_verified"])
        self.assertFalse(result["promotion_eligible"])

    def test_reject_tamper(self):
        p = self.manifest()
        (self.root / "snapshot.jsonl").write_text("tampered")
        with self.assertRaises(ValueError):
            verify_manifest(p, self.root)

    def test_reject_path_escape(self):
        with self.assertRaises(ValueError):
            verify_manifest(self.manifest("../outside.jsonl"), self.root)


if __name__ == "__main__":
    unittest.main()
