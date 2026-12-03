"""V12.3 live xG signal contract — descriptive diagnostics only.

Validates two chronological cumulative-xG snapshots from one unchanged
provider/model. It does not authenticate the provider, infer missing xG,
estimate causal effects, produce goal probabilities, or authorize betting.
"""
from datetime import datetime
import math
import re

ID = re.compile(r"^[A-Za-z0-9_.:-]{1,128}$")
MAX_CLOCK = 5400
MIN_WINDOW = 60
MAX_WINDOW = 1800
EPS = 1e-9


def _require(condition, reason):
    if not condition:
        raise ValueError(reason)


def _id(value, field):
    _require(type(value) is str and ID.fullmatch(value) is not None,
             "INVALID_" + field.upper())
    return value


def _time(value, field):
    _require(type(value) is str, "INVALID_" + field.upper())
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("INVALID_" + field.upper()) from exc
    _require(result.utcoffset() is not None, "NAIVE_" + field.upper())
    return result


def _clock(value):
    _require(type(value) is int and 0 <= value <= MAX_CLOCK,
             "INVALID_REGULATION_CLOCK")
    return value


def _xg(value, field):
    _require(type(value) in (int, float) and math.isfinite(value)
             and 0.0 <= value <= 20.0, "INVALID_" + field.upper())
    return float(value)


def _snapshot(row, now):
    _require(type(row) is dict, "INVALID_SNAPSHOT")
    fixture = _id(row.get("fixture_id"), "fixture_id")
    provider = _id(row.get("provider_id"), "provider_id")
    model = _id(row.get("xg_model_id"), "xg_model_id")
    clock = _clock(row.get("clock_s"))
    kickoff = _time(row.get("kickoff_utc"), "kickoff_utc")
    observed = _time(row.get("observed_utc"), "observed_utc")
    captured = _time(row.get("captured_utc"), "captured_utc")
    _require(kickoff <= observed <= captured <= now,
             "INVALID_SNAPSHOT_CHRONOLOGY")
    _require((observed - kickoff).total_seconds() + EPS >= clock,
             "CLOCK_EXCEEDS_WALL_TIME")
    home = _xg(row.get("home_xg"), "home_xg")
    away = _xg(row.get("away_xg"), "away_xg")
    return {
        "fixture_id": fixture, "provider_id": provider,
        "xg_model_id": model, "clock_s": clock,
        "kickoff": kickoff, "observed": observed, "captured": captured,
        "home_xg": home, "away_xg": away,
    }


def audit_window(first, latest, now_utc):
    """Return bounded xG deltas/rates; never a calibrated probability.

    Both snapshots must belong to the same fixture, provider and xG model.
    Missing values, provider/model changes, clock regressions and future
    observations fail closed. Rates are descriptive xG per 90 elapsed minutes.
    """
    now = _time(now_utc, "now_utc")
    a = _snapshot(first, now)
    b = _snapshot(latest, now)
    _require(a["fixture_id"] == b["fixture_id"], "FIXTURE_MISMATCH")
    _require(a["provider_id"] == b["provider_id"], "PROVIDER_CHANGED")
    _require(a["xg_model_id"] == b["xg_model_id"], "XG_MODEL_CHANGED")
    _require(a["kickoff"] == b["kickoff"], "KICKOFF_MISMATCH")
    _require(b["clock_s"] > a["clock_s"], "CLOCK_NOT_INCREASING")
    _require(b["observed"] > a["observed"], "OBSERVATION_NOT_INCREASING")
    _require(a["captured"] <= b["observed"], "OVERLAPPING_CAPTURE_WINDOW")

    elapsed = b["clock_s"] - a["clock_s"]
    _require(MIN_WINDOW <= elapsed <= MAX_WINDOW, "WINDOW_OUT_OF_RANGE")
    home_delta = b["home_xg"] - a["home_xg"]
    away_delta = b["away_xg"] - a["away_xg"]
    _require(home_delta >= -EPS and away_delta >= -EPS,
             "CUMULATIVE_XG_REGRESSION")
    home_delta = max(0.0, home_delta)
    away_delta = max(0.0, away_delta)
    scale = 5400.0 / elapsed

    return {
        "schema": "football-king-live-xg-signal-v1",
        "status": "HOLD",
        "production_recommendations": "DISABLED",
        "structurally_valid": True,
        "provider_authenticated": False,
        "independent_source_verified": False,
        "xg_is_actual_only_if_provider_proves_it": True,
        "fixture_id": b["fixture_id"],
        "provider_id": b["provider_id"],
        "xg_model_id": b["xg_model_id"],
        "window_seconds": elapsed,
        "home_xg_delta": home_delta,
        "away_xg_delta": away_delta,
        "home_xg_per_90_window": home_delta * scale,
        "away_xg_per_90_window": away_delta * scale,
        "net_xg_delta_home": home_delta - away_delta,
        "probabilities": None,
        "ev": None,
        "betting_eligible": False,
    }
