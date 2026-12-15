"""Fail-closed independent two-source final-result reconciliation.

This validates supplied records only. It does not fetch or authenticate sources.
"""


def _validate(record):
    required = ("fixture_id", "source_id", "source_url", "status", "home_goals", "away_goals")
    if not isinstance(record, dict) or any(k not in record for k in required):
        raise ValueError("missing result evidence fields")
    if not isinstance(record["fixture_id"], str) or not record["fixture_id"].strip():
        raise ValueError("fixture ID required")
    if not isinstance(record["source_id"], str) or not record["source_id"].strip():
        raise ValueError("source ID required")
    if not isinstance(record["source_url"], str) or not record["source_url"].startswith("https://"):
        raise ValueError("HTTPS source URL required")
    if record["status"] != "final":
        raise ValueError("non-final result")
    for key in ("home_goals", "away_goals"):
        if type(record[key]) is not int or record[key] < 0:
            raise ValueError("nonnegative integer score required")


def reconcile_results(first, second):
    _validate(first)
    _validate(second)
    if first["fixture_id"] != second["fixture_id"]:
        raise ValueError("fixture mismatch")
    if first["source_id"] == second["source_id"] or first["source_url"] == second["source_url"]:
        raise ValueError("sources must have distinct identities and URLs")
    score_a = (first["home_goals"], first["away_goals"])
    score_b = (second["home_goals"], second["away_goals"])
    if score_a != score_b:
        raise ValueError("independent sources disagree")
    home, away = score_a
    return {"fixture_id": first["fixture_id"], "home_goals": home, "away_goals": away,
            "outcome": 0 if home > away else (1 if home == away else 2),
            "two_source_consistent": True, "external_source_authenticated": False,
            "research_only": True, "promotion_eligible": False}
