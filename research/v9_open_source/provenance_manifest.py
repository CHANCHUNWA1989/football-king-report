"""Offline provenance manifest checks for research evidence.

Checks exact byte hashes and declared provenance metadata; this does NOT
authenticate external webpages or independently verify match results.
"""
import hashlib
import json
from pathlib import Path


def verify_manifest(manifest_path, evidence_root):
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    entries = manifest.get("files")
    if not isinstance(entries, list) or not entries:
        raise ValueError("manifest requires nonempty files list")
    root = Path(evidence_root).resolve()
    verified = []
    seen = set()
    for item in entries:
        if not isinstance(item, dict):
            raise ValueError("invalid manifest entry")
        rel = item.get("path")
        digest = item.get("sha256")
        if not isinstance(rel, str) or not rel or rel in seen:
            raise ValueError("invalid or duplicate evidence path")
        seen.add(rel)
        if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise ValueError("invalid sha256 digest")
        target = (root / rel).resolve()
        if not target.is_relative_to(root) or not target.is_file():
            raise ValueError("evidence path escapes root or is missing")
        actual = hashlib.sha256(target.read_bytes()).hexdigest()
        if actual != digest:
            raise ValueError("evidence digest mismatch")
        verified.append(rel)
    return {"verified_file_count": len(verified), "paths": verified,
            "external_source_verified": False, "match_result_verified": False,
            "research_only": True, "promotion_eligible": False}
