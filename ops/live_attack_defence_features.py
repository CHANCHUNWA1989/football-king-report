"""V12.4 attack/defence event feature extraction.

This module accepts provider-normalized event rows and returns transparent
counts, rates, and observed shot-xG coverage for one regulation-time window.
It does not authenticate providers, infer missing events, fit weights, predict
goals, calculate betting probabilities, or authorize recommendations.
"""
from collections import Counter
from datetime import datetime
import math
import re

ID = re.compile(r"^[A-Za-z0-9_.:-]{1,128}$")
MAX_EVENTS = 500
MAX_CLOCK = 5400
MIN_WINDOW = 60
MAX_WINDOW = 1800

SHOT_TYPES = frozenset({
    "SHOT", "SHOT_ON_TARGET", "SHOT_OFF_TARGET", "SHOT_BLOCKED", "GOAL"
})
ATTACK_TYPES = frozenset({
    "SHOT", "SHOT_ON_TARGET", "SHOT_OFF_TARGET", "SHOT_BLOCKED", "GOAL",
    "BOX_ENTRY", "FINAL_THIRD_ENTRY", "KEY_PASS", "PROGRESSIVE_CARRY",
    "HIGH_REGAIN",
})
DEFENCE_TYPES = frozenset({
    "PRESSURE", "BLOCK", "CLEARANCE", "INTERCEPTION", "TURNOVER"
})
ALLOWED_TYPES = ATTACK_TYPES | DEFENCE_TYPES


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


def _clock(value, field):
    _require(type(value) is int and 0 <= value <= MAX_CLOCK,
             "INVALID_" + field.upper())
    return value


def _event(row, *, now, kickoff, home_id, away_id, start_s, end_s):
    _require(type(row) is dict, "INVALID_EVENT")
    event_id = _id(row.get("event_id"), "event_id")
    fixture_id = _id(row.get("fixture_id"), "fixture_id")
    provider_id = _id(row.get("provider_id"), "provider_id")
    team_id = _id(row.get("team_id"), "team_id")
    event_type = row.get("event_type")
    _require(event_type in ALLOWED_TYPES, "UNKNOWN_EVENT_TYPE")
    _require(team_id in (home_id, away_id), "UNKNOWN_TEAM")
    clock = _clock(row.get("clock_s"), "event_clock")
    _require(start_s <= clock <= end_s, "EVENT_OUTSIDE_WINDOW")
    observed = _time(row.get("observed_utc"), "event_observed_utc")
    captured = _time(row.get("captured_utc"), "event_captured_utc")
    _require(kickoff <= observed <= captured <= now,
             "INVALID_EVENT_CHRONOLOGY")
    _require((observed - kickoff).total_seconds() >= clock,
             "EVENT_CLOCK_EXCEEDS_WALL_TIME")
    xg = row.get("xg")
    if event_type in SHOT_TYPES:
        if xg is not None:
            _require(type(xg) in (int, float) and math.isfinite(xg)
                     and 0.0 <= xg <= 1.0, "INVALID_SHOT_XG")
            xg = float(xg)
    else:
        _require(xg is None, "XG_ON_NON_SHOT_EVENT")
    return {
        "event_id": event_id, "fixture_id": fixture_id,
        "provider_id": provider_id, "team_id": team_id,
        "event_type": event_type, "clock_s": clock, "xg": xg,
    }


def extract_window(*, fixture_id, home_team_id, away_team_id,
                   kickoff_utc, window_start_s, window_end_s,
                   events, now_utc):
    """Extract a fixed regulation-time event window; descriptive output only."""
    fixture = _id(fixture_id, "fixture_id")
    home = _id(home_team_id, "home_team_id")
    away = _id(away_team_id, "away_team_id")
    _require(home != away, "TEAM_IDS_NOT_DISTINCT")
    kickoff = _time(kickoff_utc, "kickoff_utc")
    now = _time(now_utc, "now_utc")
    _require(kickoff <= now, "NOW_BEFORE_KICKOFF")
    start = _clock(window_start_s, "window_start_s")
    end = _clock(window_end_s, "window_end_s")
    duration = end - start
    _require(MIN_WINDOW <= duration <= MAX_WINDOW, "WINDOW_OUT_OF_RANGE")
    _require((now - kickoff).total_seconds() >= end,
             "WINDOW_EXCEEDS_WALL_TIME")
    _require(type(events) is list and len(events) <= MAX_EVENTS,
             "INVALID_EVENT_BATCH")

    parsed = []
    seen = set()
    provider_ids = set()
    previous_clock = start
    for row in events:
        item = _event(row, now=now, kickoff=kickoff,
                      home_id=home, away_id=away,
                      start_s=start, end_s=end)
        _require(item["fixture_id"] == fixture, "FIXTURE_MISMATCH")
        _require(item["event_id"] not in seen, "DUPLICATE_EVENT_ID")
        _require(item["clock_s"] >= previous_clock, "EVENT_CLOCK_REGRESSION")
        seen.add(item["event_id"])
        provider_ids.add(item["provider_id"])
        previous_clock = item["clock_s"]
        parsed.append(item)

    _require(len(provider_ids) <= 1, "MIXED_EVENT_PROVIDERS")
    teams = {}
    for team_id in (home, away):
        rows = [e for e in parsed if e["team_id"] == team_id]
        counts = Counter(e["event_type"] for e in rows)
        shots = [e for e in rows if e["event_type"] in SHOT_TYPES]
        known_xg = [e["xg"] for e in shots if e["xg"] is not None]
        attack = {
            "shots": len(shots),
            "shots_on_target": sum(e["event_type"] in
                                   ("SHOT_ON_TARGET", "GOAL") for e in shots),
            "goals": counts["GOAL"],
            "box_entries": counts["BOX_ENTRY"],
            "final_third_entries": counts["FINAL_THIRD_ENTRY"],
            "key_passes": counts["KEY_PASS"],
            "progressive_carries": counts["PROGRESSIVE_CARRY"],
            "high_regains": counts["HIGH_REGAIN"],
        }
        defence = {
            "pressures": counts["PRESSURE"],
            "blocks": counts["BLOCK"],
            "clearances": counts["CLEARANCE"],
            "interceptions": counts["INTERCEPTION"],
            "turnovers": counts["TURNOVER"],
        }
        teams[team_id] = {
            "attack": attack,
            "defence": defence,
            "known_shot_xg_sum": math.fsum(known_xg),
            "shots_with_xg": len(known_xg),
            "shots_without_xg": len(shots) - len(known_xg),
            "attack_event_rate_per_5m": {
                key: value * 300.0 / duration for key, value in attack.items()
            },
            "defence_event_rate_per_5m": {
                key: value * 300.0 / duration for key, value in defence.items()
            },
        }

    return {
        "schema": "football-king-attack-defence-window-v1",
        "status": "HOLD",
        "production_recommendations": "DISABLED",
        "fixture_id": fixture,
        "window_start_s": start,
        "window_end_s": end,
        "window_duration_s": duration,
        "events_received": len(parsed),
        "provider_ids_observed": sorted(provider_ids),
        "teams": {"home": teams[home], "away": teams[away]},
        "feature_semantics": "provider-normalized event counts and observed shot xG only",
        "provider_authenticated": False,
        "event_completeness_verified": False,
        "feature_weights_fitted": False,
        "goal_probabilities": None,
        "market_probabilities": None,
        "ev": None,
        "betting_eligible": False,
    }
