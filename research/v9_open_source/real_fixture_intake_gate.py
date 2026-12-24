"""Fail-closed real-fixture intake: never convert a preview into certified OOS evidence.

A source URL is metadata, not proof of capture time or archive authenticity.
"""
from datetime import datetime, timezone
from urllib.parse import urlsplit


def _utc(value):
    if not isinstance(value, str):
        raise ValueError("ISO UTC timestamp required")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise ValueError("invalid timestamp") from exc
    if parsed.tzinfo is None:
        raise ValueError("timezone-aware timestamp required")
    return parsed.astimezone(timezone.utc)


def classify_real_fixture_intake(intake):
    if not isinstance(intake, dict):
        raise ValueError("intake must be an object")
    for key in ("fixture_id", "kickoff_utc", "source_urls"):
        if key not in intake:
            raise ValueError("missing fixture intake field")
    if not isinstance(intake["fixture_id"], str) or not intake["fixture_id"].strip():
        raise ValueError("invalid fixture ID")
    kickoff = _utc(intake["kickoff_utc"])
    urls = intake["source_urls"]
    if not isinstance(urls, list) or not urls:
        raise ValueError("at least one HTTPS source URL required")
    for url in urls:
        if not isinstance(url, str):
            raise ValueError("invalid source URL")
        parsed = urlsplit(url)
        if (parsed.scheme != "https" or not parsed.hostname
                or parsed.username is not None or parsed.password is not None):
            raise ValueError("invalid HTTPS source URL")
    forecast = intake.get("forecast")
    has_prematch_forecast = False
    if forecast is not None:
        if not isinstance(forecast, dict):
            raise ValueError("invalid forecast")
        if "captured_utc" not in forecast or "model_version" not in forecast:
            raise ValueError("incomplete forecast")
        if not isinstance(forecast["model_version"], str) or not forecast["model_version"].strip():
            raise ValueError("invalid model version")
        capture = _utc(forecast["captured_utc"])
        if capture >= kickoff:
            raise ValueError("forecast must precede kickoff")
        if capture > datetime.now(timezone.utc):
            raise ValueError("forecast capture timestamp cannot be in the future")
        has_prematch_forecast = True
    # Even well-formed timestamps do not prove that capture was immutable.
    return {
        "fixture_id": intake["fixture_id"],
        "forecast_metadata_present": has_prematch_forecast,
        "immutable_forecast_capture_verified": False,
        "independently_verified_final_result": False,
        "certified_oos_sample_increment": 0,
        "promotion_eligible": False,
        "production_gate": "HOLD/DISABLED",
        "research_only": True,
    }
