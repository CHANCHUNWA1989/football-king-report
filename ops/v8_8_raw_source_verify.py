"""Verify original OpenLigaDB bytes before comparing with an independent receipt."""
import argparse
import hashlib
import json
from pathlib import Path
from ops.v8_8_openligadb_snapshot import normalize
from ops.v8_8_source_compare import compare

MAX_BYTES = 2 * 1024 * 1024

def verify(raw, claimed, second):
    reasons = []
    if type(raw) is not bytes or len(raw) > MAX_BYTES:
        reasons.append("RAW_BYTES_INVALID")
    if not isinstance(claimed, dict):
        reasons.append("CLAIMED_RECEIPT_INVALID")
    if not reasons:
        if claimed.get("source_sha256") != hashlib.sha256(raw).hexdigest():
            reasons.append("RAW_DIGEST_MISMATCH")
        try:
            actual = normalize(raw, claimed.get("collected_utc", ""))
        except (ValueError, TypeError, UnicodeError, KeyError):
            reasons.append("RAW_NORMALIZATION_FAILED")
        else:
            for key in ("source", "source_url", "match_id", "league_shortcut",
                        "kickoff_utc_claim", "home_team_id", "away_team_id",
                        "home", "away", "full_time_score", "source_sha256"):
                if claimed.get(key) != actual.get(key):
                    reasons.append("RAW_RECEIPT_" + key.upper() + "_MISMATCH")
    if reasons:
        result = {"schema": "football-king-v8-8-raw-source-verification-v1",
                  "status": "HOLD", "production_recommendations": "DISABLED",
                  "authenticated_samples": 0, "independent_source_authentication": False,
                  "raw_source_integrity_verified": False, "reasons": sorted(set(reasons))}
    else:
        result = compare(claimed, second)
        result["raw_source_integrity_verified"] = True
        result["raw_source_sha256"] = hashlib.sha256(raw).hexdigest()
    return result

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--raw", required=True)
    p.add_argument("--receipt", required=True)
    p.add_argument("--second-receipt", required=True)
    p.add_argument("--output", required=True)
    args = p.parse_args()
    rawpath = Path(args.raw)
    if rawpath.stat().st_size > MAX_BYTES:
        raise SystemExit("RAW_BYTES_INVALID")
    first = json.loads(Path(args.receipt).read_text(encoding="utf-8"))
    second = json.loads(Path(args.second_receipt).read_text(encoding="utf-8"))
    report = verify(rawpath.read_bytes(), first, second)
    Path(args.output).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "reasons": report["reasons"],
                      "raw_source_integrity_verified": report["raw_source_integrity_verified"]}))

if __name__ == "__main__":
    main()
