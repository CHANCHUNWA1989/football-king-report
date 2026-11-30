"""Fail-closed research evidence manifest for paired out-of-sample evaluation.

Metadata validation does not authenticate URLs or establish immutable timestamps.
"""
from datetime import datetime, timezone
from hashlib import sha256
import json
from urllib.parse import urlsplit


def _utc(s):
    if not isinstance(s, str):
        raise ValueError("ISO timestamp required")
    d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    if d.tzinfo is None:
        raise ValueError("aware timestamp required")
    return d.astimezone(timezone.utc)


def validate_paired_evidence(records):
    records = list(records)
    if not records:
        raise ValueError("empty evidence")
    ids = set()
    normalized = []
    same_host_fixtures = 0
    for record in records:
        required = ("fixture_id", "kickoff_utc", "captured_utc",
                    "baseline_version", "challenger_version",
                    "baseline_probs", "challenger_probs",
                    "result_available_utc", "result_source_a", "result_source_b",
                    "result_url_a", "result_url_b", "home_goals", "away_goals")
        if not isinstance(record, dict) or any(k not in record for k in required):
            raise ValueError("incomplete paired evidence")
        fid = record["fixture_id"]
        if not isinstance(fid, str) or not fid or fid in ids:
            raise ValueError("duplicate or invalid fixture")
        ids.add(fid)
        if not all(isinstance(record[k], str) and record[k].strip()
                   for k in ("baseline_version", "challenger_version",
                             "result_source_a", "result_source_b")):
            raise ValueError("missing model or result source")
        if record["baseline_version"] == record["challenger_version"]:
            raise ValueError("paired evaluation requires distinct model versions")
        if record["result_source_a"] == record["result_source_b"]:
            raise ValueError("result sources must differ")
        if any(not isinstance(record[k], str) or not record[k].startswith("https://")
               for k in ("result_url_a", "result_url_b")):
            raise ValueError("source URLs required")
        if record["result_url_a"] == record["result_url_b"]:
            raise ValueError("distinct source URLs required")
        hosts = []
        for key in ("result_url_a", "result_url_b"):
            parsed = urlsplit(record[key])
            if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
                raise ValueError("invalid result source HTTPS URL")
            hosts.append(parsed.hostname.lower())
        if hosts[0] == hosts[1]:
            same_host_fixtures += 1
            raise ValueError("result evidence must use distinct source hosts")
        # A common registrable parent can indicate a shared publisher even when
        # the subdomains differ. This is conservative, not proof of independence.
        def parent_domain(host):
            parts = host.rstrip(".").split(".")
            return ".".join(parts[-2:]) if len(parts) >= 2 else host
        if parent_domain(hosts[0]) == parent_domain(hosts[1]):
            raise ValueError("result sources share a parent domain")
        captured, kickoff, available = (_utc(record[k]) for k in
                                        ("captured_utc", "kickoff_utc", "result_available_utc"))
        if not captured < kickoff < available:
            raise ValueError("invalid prediction/result chronology")
        for key in ("baseline_probs", "challenger_probs"):
            p = record[key]
            from math import isfinite
            if not isinstance(p, (tuple, list)) or len(p) != 3 or any(
                    type(v) not in (int, float) or not isfinite(v) or v < 0 or v > 1 for v in p
            ) or abs(sum(p) - 1) > 1e-8:
                raise ValueError("invalid probabilities")
        if any(type(record[k]) is not int or record[k] < 0 for k in ("home_goals", "away_goals")):
            raise ValueError("invalid score")
        normalized.append(record)
    digest = sha256(json.dumps(sorted(normalized, key=lambda x: x["fixture_id"]),
                               sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {"fixture_count": len(ids), "manifest_sha256": digest,
            "same_host_fixture_count": same_host_fixtures,
            "all_result_pairs_distinct_hosts": same_host_fixtures == 0,
            "structural_checks_passed": True, "independent_sources_authenticated": False,
            "immutable_capture_verified": False, "research_only": True,
            "promotion_eligible": False}
