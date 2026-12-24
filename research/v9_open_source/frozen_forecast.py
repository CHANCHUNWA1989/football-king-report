"""Separate outcome-free pre-match forecasts from post-match settlements.

Strictly reject outcome/result fields in pre-match snapshots to prevent
post-hoc target contamination. Research only; no production promotion.
"""
from datetime import datetime, timezone
from math import isfinite
from result_reconciliation import reconcile_results


def _utc(value):
    if not isinstance(value, str):
        raise ValueError("timestamp must be string")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("timezone required")
    return parsed.astimezone(timezone.utc)


def freeze_forecast(record):
    if not isinstance(record, dict):
        raise ValueError("forecast must be object")
    if any(key in record for key in ("outcome", "home_goals", "away_goals", "result", "settlement")):
        raise ValueError("post-match result embedded in pre-match forecast")
    required = ("fixture_id", "model_version", "captured_utc", "kickoff_utc", "probs")
    if any(key not in record for key in required):
        raise ValueError("missing pre-match forecast field")
    if not isinstance(record["fixture_id"], str) or not record["fixture_id"].strip():
        raise ValueError("invalid fixture ID")
    if not isinstance(record["model_version"], str) or not record["model_version"].strip():
        raise ValueError("invalid model version")
    if not _utc(record["captured_utc"]) < _utc(record["kickoff_utc"]):
        raise ValueError("forecast not captured before kickoff")
    p = record["probs"]
    if not isinstance(p, (list, tuple)) or len(p) != 3 or any(type(v) not in (int, float) or not isfinite(v) or v < 0 or v > 1 for v in p):
        raise ValueError("invalid 1X2 probability vector")
    if abs(sum(p) - 1) > 1e-6:
        raise ValueError("1X2 probabilities not normalized")
    return {"fixture_id": record["fixture_id"], "model_version": record["model_version"],
            "captured_utc": record["captured_utc"], "kickoff_utc": record["kickoff_utc"],
            "probs": list(p), "research_only": True}


def settle_forecast(frozen, first_result, second_result):
    forecast = freeze_forecast(frozen)
    result = reconcile_results(first_result, second_result)
    if forecast["fixture_id"] != result["fixture_id"]:
        raise ValueError("forecast/result fixture mismatch")
    return {"fixture_id": forecast["fixture_id"], "model_version": forecast["model_version"],
            "probs": forecast["probs"], "outcome": result["outcome"],
            "two_source_consistent": True, "external_source_authenticated": False,
            "research_only": True, "promotion_eligible": False}
