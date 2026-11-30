"""Compare two independently preserved raw result files, fail closed."""
import argparse
import hashlib
import json
from pathlib import Path
from ops.v8_8_openligadb_snapshot import normalize
from ops.v8_8_source_compare import compare

MAX_BYTES = 2 * 1024 * 1024

def _validate(raw, receipt):
    reasons = []
    if type(raw) is not bytes or not raw or len(raw) > MAX_BYTES:
        return ["RAW_BYTES_INVALID"]
    if not isinstance(receipt, dict):
        return ["INVALID_RECEIPT"]
    if receipt.get("source_sha256") != hashlib.sha256(raw).hexdigest():
        reasons.append("RAW_DIGEST_MISMATCH")
    # The OpenLigaDB parser only authenticates structure and matching raw bytes,
    # never publisher identity or independent capture.
    if receipt.get("source") == "openligadb":
        try:
            expected = normalize(raw, receipt.get("collected_utc", ""))
        except (ValueError, TypeError, UnicodeError, KeyError, json.JSONDecodeError):
            reasons.append("RAW_NORMALIZATION_FAILED")
        else:
            for field in ("source_url", "match_id", "league_shortcut", "kickoff_utc_claim",
                          "home_team_id", "away_team_id", "home", "away", "full_time_score"):
                if receipt.get(field) != expected.get(field):
                    reasons.append("RAW_RECEIPT_" + field.upper() + "_MISMATCH")
    else:
        # No parser for the second publisher: do not mistake a hash match for
        # independent confirmation of the claimed score.
        reasons.append("SECOND_SOURCE_PARSER_UNAVAILABLE")
    return sorted(set(reasons))

def compare_raw_sources(first_raw, first_receipt, second_raw, second_receipt):
    first_issues = _validate(first_raw, first_receipt)
    second_issues = _validate(second_raw, second_receipt)
    result = compare(first_receipt, second_receipt)
    reasons = set(result["reasons"])
    reasons.update("FIRST_" + reason for reason in first_issues)
    reasons.update("SECOND_" + reason for reason in second_issues)
    result["reasons"] = sorted(reasons)
    result["first_raw_integrity_verified"] = not first_issues
    result["second_raw_integrity_verified"] = not second_issues
    result["both_raw_integrity_verified"] = not first_issues and not second_issues
    result["self_reported_sources_agree"] = result["self_reported_sources_agree"] and not reasons
    result["independent_source_authentication"] = False
    result["authenticated_samples"] = 0
    result["status"] = "HOLD"
    result["production_recommendations"] = "DISABLED"
    return result

def main():
    p = argparse.ArgumentParser()
    for name in ("first-raw", "first-receipt", "second-raw", "second-receipt", "output"):
        p.add_argument("--" + name, required=True)
    args = p.parse_args()
    def read_raw(path):
        p = Path(path)
        if p.stat().st_size > MAX_BYTES:
            raise SystemExit("RAW_BYTES_INVALID")
        return p.read_bytes()
    result = compare_raw_sources(read_raw(args.first_raw),
                                 json.loads(Path(args.first_receipt).read_text(encoding="utf-8")),
                                 read_raw(args.second_raw),
                                 json.loads(Path(args.second_receipt).read_text(encoding="utf-8")))
    Path(args.output).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "reasons": result["reasons"],
                      "both_raw_integrity_verified": result["both_raw_integrity_verified"]}))

if __name__ == "__main__":
    main()
