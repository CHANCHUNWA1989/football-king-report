"""Fail-closed availability and provenance checks for historical model rates.

A recorded URL is not proof of independent verification or immutability.
"""
from datetime import datetime, timezone
from math import isfinite


def _utc(value):
    if not isinstance(value, datetime) or value.tzinfo is None:
        raise ValueError("timezone-aware timestamp required")
    return value.astimezone(timezone.utc)


def validate_rate_provenance(rows, *, captured_utc):
    cutoff = _utc(captured_utc)
    rows = list(rows)
    if not rows:
        raise ValueError("empty provenance")
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("invalid provenance row")
        required = ("fixture_id", "kickoff_utc", "rate_available_utc",
                    "rate_captured_utc", "source_id", "source_url",
                    "home_rate", "away_rate")
        if any(key not in row for key in required):
            raise ValueError("missing rate provenance")
        if not all(isinstance(row[k], str) and row[k].strip()
                   for k in ("fixture_id", "source_id", "source_url")):
            raise ValueError("blank provenance identity")
        if not row["source_url"].startswith("https://"):
            raise ValueError("HTTPS provenance URL required")
        kickoff = _utc(row["kickoff_utc"])
        available = _utc(row["rate_available_utc"])
        captured = _utc(row["rate_captured_utc"])
        if not (available <= captured < kickoff < cutoff):
            raise ValueError("rate not demonstrably available before historical kickoff")
        if any(type(row[k]) not in (int, float) or not isfinite(row[k]) or row[k] <= 0
               for k in ("home_rate", "away_rate")):
            raise ValueError("invalid historical goal rates")
        if row["fixture_id"] in seen:
            raise ValueError("duplicate fixture")
        seen.add(row["fixture_id"])
    return {"validated_rows": len(rows), "timestamp_checks_passed": True,
            "external_source_verified": False, "immutable_archive_verified": False,
            "research_only": True, "promotion_eligible": False}
