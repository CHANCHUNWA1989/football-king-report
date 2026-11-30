"""V9.0 independent pre-match evidence gate. Research only; fail closed."""
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

def _time(value):
    if not isinstance(value, str):
        raise ValueError("INVALID_TIMESTAMP")
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("NAIVE_TIMESTAMP")
    return dt.astimezone(timezone.utc)

def evaluate(candidate):
    reasons = []
    if not isinstance(candidate, dict):
        return {"status": "HOLD", "production_recommendations": "DISABLED",
                "verified_ev": None, "reasons": ["INVALID_CANDIDATE"]}
    try:
        kickoff = _time(candidate["kickoff_utc"])
        captured = _time(candidate["captured_utc"])
        if captured >= kickoff:
            reasons.append("NOT_PREMATCH")
    except (KeyError, TypeError, ValueError, OverflowError):
        reasons.append("INVALID_CAPTURE_CLOCK")
    sources = candidate.get("independent_sources")
    if not isinstance(sources, list) or len(sources) < 2:
        reasons.append("TWO_SOURCES_REQUIRED")
    else:
        ids = [s.get("provider") for s in sources if isinstance(s, dict)]
        if len(ids) != len(sources) or any(not isinstance(x, str) or not x.strip() for x in ids) or len(set(ids)) < 2:
            reasons.append("INDEPENDENT_PROVIDERS_REQUIRED")
        if any(not isinstance(s, dict) or not s.get("raw_digest_sha256") or not s.get("receipt_uri")
               for s in sources):
            reasons.append("RAW_RECEIPTS_REQUIRED")
    try:
        probability = Decimal(str(candidate["model_probability"]))
        odds = Decimal(str(candidate["decimal_odds"]))
        if not (probability.is_finite() and odds.is_finite() and
                Decimal("0") <= probability <= Decimal("1") and odds > 1):
            raise ValueError("INVALID_NUMERIC_RANGE")
        ev = probability * odds - 1
    except (KeyError, TypeError, ValueError, InvalidOperation):
        reasons.append("INVALID_PROBABILITY_OR_ODDS")
        ev = None
    if candidate.get("market_timestamp_utc") is None or not candidate.get("market_source"):
        reasons.append("MARKET_PROVENANCE_REQUIRED")
    else:
        try:
            market_time = _time(candidate["market_timestamp_utc"])
            if "captured" in locals() and "kickoff" in locals() and not (market_time <= captured < kickoff):
                reasons.append("INVALID_MARKET_TIME_ORDER")
        except (TypeError, ValueError, OverflowError):
            reasons.append("INVALID_MARKET_TIMESTAMP")
    if candidate.get("out_of_sample_validated") is not True:
        reasons.append("OOS_VALIDATION_REQUIRED")
    return {"status": "RESEARCH_EVIDENCE_COMPLETE" if not reasons else "HOLD",
            "production_recommendations": "DISABLED",
            "production_authorized": False,
            "verified_ev": str(ev) if not reasons and ev is not None else None,
            "reasons": sorted(set(reasons))}
