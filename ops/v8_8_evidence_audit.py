"""V8.8 fail-closed audit of published research evidence. No network or betting."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

def utc(value):
    if not isinstance(value, str):
        raise ValueError("MISSING_TIMESTAMP")
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("NAIVE_TIMESTAMP")
    return dt.astimezone(timezone.utc)

def audit(site, now=None):
    site = Path(site)
    now = now or datetime.now(timezone.utc)
    reasons = []
    documents = {}
    for name in ("production_gate", "research_selections", "status"):
        try:
            documents[name] = json.loads((site / (name + ".json")).read_text(encoding="utf-8"))
            if not isinstance(documents[name], dict):
                raise ValueError("NOT_OBJECT")
        except (OSError, ValueError, TypeError) as exc:
            reasons.append(name.upper() + "_UNREADABLE")
    # Schedule failover is evidence of source routing, never executable odds.
    try:
        failover = json.loads((site / "free_source_failover.json").read_text(encoding="utf-8"))
        if not isinstance(failover, dict):
            raise ValueError("NOT_OBJECT")
        if (failover.get("schema") != "football-king-free-source-failover-v1"
                or failover.get("production_recommendations") != "DISABLED"
                or failover.get("schedule_only") is not True
                or failover.get("executable_odds_fallback_available") is not False
                or failover.get("can_generate_model_predictions") is not False):
            reasons.append("UNSAFE_SOURCE_FAILOVER")
        state = failover.get("status")
        expected_source = {"PRIMARY_SCHEDULE_ONLY": "secondary_free_sources",
                           "BACKUP_SCHEDULE_ONLY": "openligadb",
                           "NO_VERIFIED_SCHEDULE_SOURCE": None}
        if state not in expected_source or failover.get("selected_source") != expected_source.get(state):
            reasons.append("INCONSISTENT_SOURCE_FAILOVER")
        if state == "BACKUP_SCHEDULE_ONLY" and (
                type(failover.get("backup_fixture_count")) is not int
                or failover["backup_fixture_count"] <= 0):
            reasons.append("EMPTY_BACKUP_SOURCE")
        if state == "PRIMARY_SCHEDULE_ONLY" and not failover.get("available_primary_providers"):
            reasons.append("EMPTY_PRIMARY_SOURCE")
        try:
            age = (now - utc(failover["as_of_utc"])).total_seconds()
            if age < -300 or age > 36000:
                reasons.append("SOURCE_FAILOVER_STALE_OR_FUTURE")
        except (KeyError, TypeError, ValueError, OverflowError):
            reasons.append("SOURCE_FAILOVER_INVALID_TIME")
    except (OSError, ValueError, TypeError, UnicodeError):
        reasons.append("SOURCE_FAILOVER_UNREADABLE")
    for name, data in documents.items():
        if data.get("production_recommendations") != "DISABLED":
            reasons.append(name.upper() + "_NOT_DISABLED")
    gate = documents.get("production_gate", {})
    if gate.get("status") != "HOLD" or gate.get("model_promoted") is not False or gate.get("automated_release_supported") is not False:
        reasons.append("PRODUCTION_GATE_NOT_HOLD")
    # Formal authenticated samples cannot be inferred from legacy research rows.
    # Any claimed forward admission must be backed by a separately implemented,
    # independently verifiable source-proof pipeline, not this safety audit.
    if (gate.get("authenticated_forward_admission_implemented") is not False
            or gate.get("qualification_counts_authenticated") is not False
            or gate.get("authenticated_forward_samples") != 0
            or gate.get("authenticated_week_blocks") != 0
            or gate.get("authenticated_leagues_with_40") != 0):
        reasons.append("UNVERIFIED_FORMAL_QUALIFICATION")
    conditions = gate.get("conditions")
    if not isinstance(conditions, dict):
        reasons.append("INVALID_QUALIFICATION_CONDITIONS")
    for field in ("at_least_300_settled_point_in_time_samples",
                  "at_least_12_independent_week_blocks",
                  "at_least_four_leagues_with_40_completed_samples",
                  "independent_manual_research_approval"):
        if isinstance(conditions, dict) and conditions.get(field) is not False:
            reasons.append("UNVERIFIED_QUALIFICATION_CONDITION_" + field.upper())
    selections = documents.get("research_selections", {})
    if (selections.get("automatic_bets") is not False
            or selections.get("validated_positive_expected_value") is not False
            or selections.get("value_recommendation_count") != 0
            or selections.get("value_recommendations") != []
            or selections.get("market_prices_are_not_executable") is not True
            or selections.get("model_is_uncalibrated") is not True):
        reasons.append("UNSAFE_RESEARCH_SELECTIONS")
    # A green safety audit must never be interpreted as a production promotion.
    # Refuse inconsistent capture clocks and unsafe nested candidate rows.
    if gate.get("production_authorized") is True or gate.get("automatic_bets") is True:
        reasons.append("PRODUCTION_PROMOTION_FORBIDDEN")
    if selections.get("status") not in ("HOLD", "RESEARCH_ONLY", None):
        reasons.append("UNSAFE_SELECTION_STATUS")
    for field in ("selections", "reviews", "model_only_watchlist"):
        rows = selections.get(field, [])
        if not isinstance(rows, list):
            reasons.append("INVALID_" + field.upper())
            continue
        for row in rows:
            if not isinstance(row, dict) or (
                row.get("production_recommendations") != "DISABLED"
                or row.get("value_bet_verified") is not False
                or row.get("suggested_stake") is not None
            ):
                reasons.append("UNSAFE_" + field.upper() + "_ITEM")
                break
    try:
        checked = utc(documents.get("status", {})["checked_utc"])
        selected = utc(selections["as_of_utc"])
        if abs((checked - selected).total_seconds()) > 1800:
            reasons.append("RESEARCH_CAPTURE_CLOCK_MISMATCH")
    except (KeyError, TypeError, ValueError, OverflowError):
        reasons.append("RESEARCH_CAPTURE_CLOCK_INVALID")
    for name in ("status", "research_selections"):
        data = documents.get(name, {})
        field = "checked_utc" if name == "status" else "as_of_utc"
        try:
            age = (now - utc(data[field])).total_seconds()
            if age < -300 or age > 36000:
                reasons.append(name.upper() + "_STALE_OR_FUTURE")
        except (KeyError, ValueError, TypeError, OverflowError):
            reasons.append(name.upper() + "_INVALID_TIME")
    return {"schema": "football-king-v8-8-audit-v1",
            "status": "PASS_RESEARCH_SAFETY_ONLY" if not reasons else "HOLD",
            "production_recommendations": "DISABLED",
            "production_authorized": False,
            "reasons": sorted(set(reasons))}

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", required=True)
    args = parser.parse_args()
    result = audit(args.site)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    raise SystemExit(0 if result["status"] == "PASS_RESEARCH_SAFETY_ONLY" else 1)
