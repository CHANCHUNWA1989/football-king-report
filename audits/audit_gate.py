#!/usr/bin/env python3
"""Offline research receipt validation. Never authorizes production activity."""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

REQUIRED = ("system", "commit_sha", "ci_run_url", "ci_conclusion",
            "evidence_status", "production_enabled")
ALLOWED = {"PASS", "FAIL", "UNKNOWN", "HOLD"}
SHA_RE = re.compile(r"[0-9a-f]{40}\Z")
RUN_PATH_RE = re.compile(r"/[^/]+/[^/]+/actions/runs/[1-9][0-9]*\Z")

def validate(receipt):
    if not isinstance(receipt, dict):
        return False, "receipt must be an object"
    missing = [key for key in REQUIRED if key not in receipt]
    if missing:
        return False, "missing: " + ", ".join(missing)
    if receipt["evidence_status"] not in ALLOWED:
        return False, "invalid evidence status"
    if type(receipt["production_enabled"]) is not bool or receipt["production_enabled"]:
        return False, "production must explicitly remain disabled"
    if receipt["ci_conclusion"] != "success":
        return False, "CI has not succeeded"
    if receipt["evidence_status"] != "PASS":
        return False, "independent evidence is not PASS"
    sha = receipt["commit_sha"]
    if not isinstance(sha, str) or not SHA_RE.fullmatch(sha):
        return False, "commit SHA must be full lowercase hex"
    url = receipt["ci_run_url"]
    if not isinstance(url, str):
        return False, "invalid CI run URL"
    try:
        parsed = urlsplit(url)
    except ValueError:
        return False, "invalid CI run URL"
    if (parsed.scheme != "https" or parsed.netloc != "github.com" or
            not RUN_PATH_RE.fullmatch(parsed.path) or parsed.query or parsed.fragment):
        return False, "CI URL must be an exact GitHub Actions run link"
    if not isinstance(receipt["system"], str) or not receipt["system"].strip():
        return False, "system name required"
    return True, "receipt schema valid; production remains disabled"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.receipt.read_text(encoding="utf-8"))
        valid, reason = validate(data)
    except (OSError, ValueError) as exc:
        valid, reason = False, str(exc)
    print(("PASS: " if valid else "HOLD: ") + reason)
    return 0 if valid else 1

if __name__ == "__main__":
    raise SystemExit(main())
