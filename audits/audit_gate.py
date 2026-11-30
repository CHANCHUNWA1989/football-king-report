#!/usr/bin/env python3
"""Offline fail-closed gate for research status receipts. No network or orders."""
import argparse
import json
from pathlib import Path

REQUIRED = ("system", "commit_sha", "ci_run_url", "ci_conclusion",
            "evidence_status", "production_enabled")
ALLOWED = {"PASS", "FAIL", "UNKNOWN", "HOLD"}
def validate(receipt):
    if not isinstance(receipt, dict):
        return False, "receipt must be an object"
    missing = [key for key in REQUIRED if key not in receipt]
    if missing:
        return False, "missing: " + ", ".join(missing)
    if receipt["evidence_status"] not in ALLOWED:
        return False, "invalid evidence status"
    if type(receipt["production_enabled"]) is not bool:
        return False, "production_enabled must be boolean"
    if receipt["production_enabled"]:
        return False, "production enablement is forbidden in research gate"
    if receipt["ci_conclusion"] != "success":
        return False, "CI has not succeeded"
    if receipt["evidence_status"] != "PASS":
        return False, "independent evidence is not PASS"
    sha = receipt["commit_sha"]
    if not isinstance(sha, str) or len(sha) != 40 or any(c not in "0123456789abcdef" for c in sha):
        return False, "commit SHA must be full lowercase hex"
    url = receipt["ci_run_url"]
    if not isinstance(url, str) or not url.startswith("https://github.com/") or "/actions/runs/" not in url:
        return False, "missing GitHub Actions run URL"
    if not isinstance(receipt["system"], str) or not receipt["system"].strip():
        return False, "system name required"
    return True, "offline evidence receipt valid; production remains disabled"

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
