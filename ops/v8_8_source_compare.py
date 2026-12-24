"""Fail-closed offline cross-source result receipt comparison.

Matching self-reported records are NOT independent publisher authentication.
"""
import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

SHA = re.compile(r"^[0-9a-f]{64}$")
def _utc(value):
    if not isinstance(value, str):
        return None
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if stamp.tzinfo is None or stamp.utcoffset().total_seconds() != 0:
            return None
        return stamp.astimezone(timezone.utc)
    except (ValueError, TypeError, OverflowError):
        return None

def _host(url):
    """Normalize DNS presentation, not publisher identity."""
    return urlsplit(url).hostname.rstrip(".").lower()

def _valid(receipt):
    if not isinstance(receipt, dict):
        return False
    if receipt.get("schema") != "football-king-v8-8-single-source-result-v1":
        return False
    digest = receipt.get("source_sha256")
    score = receipt.get("full_time_score")
    url = receipt.get("source_url")
    if not isinstance(digest, str) or not SHA.fullmatch(digest):
        return False
    if not isinstance(url, str) or len(url) > 2048:
        return False
    try:
        parsed = urlsplit(url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.port not in (None, 443):
            return False
    except ValueError:
        return False
    if not isinstance(score, list) or len(score) != 2 or any(type(v) is not int or not 0 <= v <= 50 for v in score):
        return False
    if not all(isinstance(receipt.get(k), str) and receipt[k].strip() for k in ("home", "away", "collected_utc")):
        return False
    if _utc(receipt["collected_utc"]) is None:
        return False
    kickoff = receipt.get("kickoff_utc_claim")
    if kickoff is not None:
        parsed_kickoff = _utc(kickoff)
        if parsed_kickoff is None or _utc(receipt["collected_utc"]) < parsed_kickoff:
            return False
    match_id = receipt.get("match_id")
    return match_id is None or (type(match_id) is int and match_id > 0)


def compare(a, b):
    reasons = []
    if not _valid(a) or not _valid(b):
        reasons.append("INVALID_RECEIPT")
    else:
        if a["source_sha256"] == b["source_sha256"]:
            reasons.append("REUSED_RAW_SOURCE_DIGEST")
        if a["source_url"] == b["source_url"]:
            reasons.append("SAME_SOURCE_URL")
        if _host(a["source_url"]) == _host(b["source_url"]):
            reasons.append("SAME_SOURCE_HOST")
        if a.get("source") == b.get("source"):
            reasons.append("SAME_DECLARED_SOURCE")
        if a.get("match_id") is not None and b.get("match_id") is not None and a["match_id"] != b["match_id"]:
            reasons.append("FIXTURE_MATCH_ID_MISMATCH")
        for key in ("league_shortcut", "kickoff_utc_claim", "home", "away"):
            if a.get(key) != b.get(key):
                reasons.append("FIXTURE_" + key.upper() + "_MISMATCH")
        if a["full_time_score"] != b["full_time_score"]:
            reasons.append("FULL_TIME_SCORE_CONFLICT")
    return {"schema": "football-king-v8-8-source-comparison-v1",
            "status": "HOLD", "production_recommendations": "DISABLED",
            "authenticated_samples": 0, "formal_metrics": None,
            "self_reported_sources_agree": not reasons,
            "independent_source_authentication": False,
            "reasons": sorted(set(reasons))}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--first", required=True)
    p.add_argument("--second", required=True)
    p.add_argument("--output", required=True)
    args = p.parse_args()
    a, b = (json.loads(Path(p).read_text(encoding="utf-8")) for p in (args.first, args.second))
    Path(args.output).write_text(json.dumps(compare(a, b), indent=2) + "\n", encoding="utf-8")

if __name__ == "__main__":
    main()
