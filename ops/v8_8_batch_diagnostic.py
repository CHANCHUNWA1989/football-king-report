"""Read-only, bounded multi-archive evidence diagnostic. Never certifies samples."""
import argparse
import base64
import binascii
import json
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit
from ops.forward_evidence_pipeline import audit_batches, MAX_BATCHES, MAX_BATCH_BYTES
from ops.forward_forecast_binding import MAX_ROWS

def _source_locator_issues(claim):
    """URL metadata is a locator only, never proof of publisher independence."""
    if not isinstance(claim, dict):
        return ["INVALID_CLAIM_SOURCE_RECORD"]
    evidence = claim.get("evidence")
    if not isinstance(evidence, dict):
        return ["MISSING_SOURCE_EVIDENCE"]
    results = evidence.get("results")
    if not isinstance(results, list) or len(results) != 2:
        return ["MISSING_TWO_RESULT_SOURCES"]
    issues = []
    hosts = []
    for idx, result in enumerate(results):
        if not isinstance(result, dict):
            issues.append("INVALID_RESULT_SOURCE_" + str(idx))
            continue
        url = result.get("source_url")
        if not isinstance(url, str) or len(url) > 2048:
            issues.append("MISSING_SOURCE_URL_" + str(idx))
            continue
        try:
            parsed = urlsplit(url)
            valid = (parsed.scheme == "https" and bool(parsed.hostname)
                     and parsed.username is None and parsed.password is None
                     and not any(c.isspace() for c in url))
        except ValueError:
            valid = False
        if not valid:
            issues.append("INVALID_SOURCE_URL_" + str(idx))
        else:
            hosts.append(parsed.hostname.lower())
    if len(hosts) == 2 and hosts[0] == hosts[1]:
        issues.append("SAME_SOURCE_HOST_NOT_INDEPENDENT")
    return issues

def inspect_manifest(manifest):
    if not isinstance(manifest, dict) or manifest.get("schema") != "football-king-v8-8-batch-manifest-v1":
        raise ValueError("INVALID_MANIFEST_SCHEMA")
    if set(manifest) != {"schema", "batches"}:
        raise ValueError("UNEXPECTED_MANIFEST_FIELDS")
    items = manifest.get("batches")
    if not isinstance(items, list) or len(items) > MAX_BATCHES:
        raise ValueError("INVALID_BATCH_COUNT")
    batches = []
    size = rows = 0
    seen_archives = set()
    repeated_archives = 0
    for item in items:
        if not isinstance(item, dict) or set(item) != {"archive_base64", "expected_sha256", "claims"}:
            raise ValueError("INVALID_BATCH")
        if not isinstance(item["archive_base64"], str):
            raise ValueError("INVALID_BASE64_ARCHIVE")
        if len(item["archive_base64"]) > (16 * 1024 * 1024 * 4 // 3 + 8):
            raise ValueError("OVERSIZED_ENCODED_ARCHIVE")
        try:
            raw = base64.b64decode(item["archive_base64"], validate=True)
        except (ValueError, TypeError, binascii.Error):
            raise ValueError("INVALID_BASE64_ARCHIVE") from None
        if (not isinstance(item["expected_sha256"], str)
                or len(item["expected_sha256"]) != 64
                or any(c not in "0123456789abcdef" for c in item["expected_sha256"])
                or not isinstance(item["claims"], list)):
            raise ValueError("INVALID_BATCH_FIELDS")
        if len(raw) > 16 * 1024 * 1024:
            raise ValueError("OVERSIZED_ARCHIVE")
        size += len(raw)
        rows += len(item["claims"])
        if size > MAX_BATCH_BYTES or rows > MAX_ROWS:
            raise ValueError("AGGREGATE_BUDGET_EXCEEDED")
        if item["expected_sha256"] in seen_archives:
            repeated_archives += 1
        seen_archives.add(item["expected_sha256"])
        batches.append({"raw": raw, "expected_sha256": item["expected_sha256"], "claims": item["claims"]})
    result = audit_batches(batches)
    reasons = Counter()
    for report in result["reports"]:
        for row in report["rows"]:
            for reason in set(row.get("reasons", [])) | set(row.get("cross_archive_reasons", [])):
                reasons[reason] += 1
    # A review queue points to batch/claim indices, not untrusted source payloads.
    severe = ("MISMATCH", "CONFLICT", "INVALID", "UNREADABLE", "DUPLICATE", "REUSED", "NO_EXACT", "AMBIGUOUS")
    review_queue = []
    for batch_index, report in enumerate(result["reports"]):
        for row in report["rows"]:
            flags = sorted(set(row.get("reasons", [])) | set(row.get("cross_archive_reasons", [])))
            if flags:
                review_queue.append({"batch_index": batch_index, "claim_index": row["index"],
                                     "priority": "HIGH" if any(any(token in flag for token in severe) for flag in flags) else "REVIEW",
                                     "reasons": flags})
    # Check claimed source locators, but never fetch URLs or infer independence.
    for batch_index, batch in enumerate(batches):
        for claim_index, claim in enumerate(batch["claims"]):
            issues = _source_locator_issues(claim)
            if issues:
                review_queue.append({"batch_index": batch_index, "claim_index": claim_index,
                                     "priority": "HIGH", "reasons": issues})
                for issue in issues:
                    reasons[issue] += 1
    review_queue.sort(key=lambda row: (row["priority"] != "HIGH", row["batch_index"], row["claim_index"]))
    # This is a non-certifying triage checklist, not a substitute for source inspection.
    review_requirements = [
        {"id": "FORECAST_ARCHIVE", "required": "Externally timestamped immutable pre-kickoff archive with independently pinned digest"},
        {"id": "FIXTURE_IDENTITY", "required": "League, teams, event identity and UTC kickoff matched across sources"},
        {"id": "INDEPENDENT_RESULTS", "required": "Two genuinely independent publishers with original full-time result evidence"},
        {"id": "MARKET_SNAPSHOT", "required": "Licensed executable bookmaker market, odds and collection timestamp"},
        {"id": "OUT_OF_SAMPLE", "required": "Leakage-free paired forward evaluation and manual research approval"},
    ]
    priority_counts = dict(sorted(Counter(row["priority"] for row in review_queue).items()))
    # These diagnostics cannot authenticate publisher independence or real outcomes.
    return {"schema": "football-king-v8-8-batch-diagnostic-v1",
            "status": "HOLD", "production_recommendations": "DISABLED",
            "authenticated_samples": 0, "formal_metrics": None,
            "batch_count": result["batch_count"],
            "distinct_archive_digest_count": len(seen_archives),
            "repeated_archive_digest_count": repeated_archives,
            "candidate_count": result["candidate_count"],
            "distinct_exact_fixture_count": result["distinct_exact_fixture_count"],
            "repeated_observation_count": result["repeated_observation_count"],
            "conflicting_fixture_count": result["conflicting_fixture_count"],
            "reason_observation_counts": dict(sorted(reasons.items())),
            "review_queue": review_queue,
            "review_queue_count": len(review_queue),
            "review_priority_counts": priority_counts,
            "review_requirements": review_requirements,
            "independent_requirements_verified": False,
            "requires_independent_source_attestation": True,
            "candidate_counts_are_not_authenticated": True,
            "reports": result["reports"]}

def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("DUPLICATE_MANIFEST_KEY")
        result[key] = value
    return result

def _reject_constant(value):
    raise ValueError("NONFINITE_MANIFEST_NUMBER")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    path = Path(args.manifest)
    if path.stat().st_size > 90 * 1024 * 1024:
        raise ValueError("MANIFEST_TOO_LARGE")
    result = inspect_manifest(json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique, parse_constant=_reject_constant))
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "HOLD", "candidate_count": result["candidate_count"],
                      "authenticated_samples": 0, "conflicts": result["conflicting_fixture_count"]}))

if __name__ == "__main__":
    main()
