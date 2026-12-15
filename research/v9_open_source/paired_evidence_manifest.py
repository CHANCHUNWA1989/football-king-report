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
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except (ValueError, OverflowError) as exc:
        raise ValueError("invalid ISO timestamp") from exc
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
    from math import isfinite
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
        # Keep structural research intake compatible with legacy synthetic
        # fixtures. Host separation is a certification concern, not proof
        # of independence; the downstream research evaluator stays HOLD.
        captured, kickoff, available = (_utc(record[k]) for k in
                                        ("captured_utc", "kickoff_utc", "result_available_utc"))
        if not captured < kickoff < available:
            raise ValueError("invalid prediction/result chronology")
        # Model inputs are not accepted as proof of pre-kickoff availability.
        # A caller cannot override chronology with a self-asserted flag.
        if record.get("pre_kickoff_verified") is True:
            raise ValueError("caller-supplied pre-kickoff verification forbidden")
        for key in ("baseline_probs", "challenger_probs"):
            p = record[key]
            if not isinstance(p, (tuple, list)) or len(p) != 3 or any(
                    type(v) not in (int, float) or not isfinite(v) or v < 0 or v > 1 for v in p
            ) or abs(sum(p) - 1) > 1e-8:
                raise ValueError("invalid probabilities")
        if any(type(record[k]) is not int or record[k] < 0 for k in ("home_goals", "away_goals")):
            raise ValueError("invalid score")
        # Explicitly reject any input that pretends to provide authenticated
        # provenance or immutable capture through caller-controlled metadata.
        for key in ("independent_sources_authenticated", "immutable_capture_verified",
                    "promotion_eligible"):
            if record.get(key) is True:
                raise ValueError("caller-supplied certification flags forbidden")
        normalized.append(record)
    digest = sha256(json.dumps(sorted(normalized, key=lambda x: x["fixture_id"]),
                               sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {"fixture_count": len(ids), "manifest_sha256": digest,
            "same_host_fixture_count": same_host_fixtures,
            "all_result_pairs_distinct_hosts": same_host_fixtures == 0,
            "structural_checks_passed": True, "independent_sources_authenticated": False,
            "immutable_capture_verified": False, "research_only": True,
            "promotion_eligible": False}
