"""Research-only adapter to actual penaltyblog model fitting and prediction.

No market odds, no model promotion, and no claims of out-of-sample gains.
Only accepts chronological pre-match training rows supplied by the caller.
"""
from datetime import datetime, timezone


def _utc(value):
    if not isinstance(value, datetime) or value.tzinfo is None:
        raise ValueError("timezone-aware datetime required")
    return value.astimezone(timezone.utc)


def fit_penaltyblog_poisson(training_rows, *, captured_utc):
    """Fit upstream PoissonGoalsModel on strictly earlier final matches.

    training_rows: iterable dicts with kickoff_utc, home_team, away_team,
    home_goals, away_goals, final_available_utc.
    """
    cutoff = _utc(captured_utc)
    rows = list(training_rows)
    if not rows:
        raise ValueError("empty training set")
    for r in rows:
        if not isinstance(r, dict):
            raise ValueError("invalid training row")
        if not _utc(r["kickoff_utc"]) < cutoff or not _utc(r["final_available_utc"]) < cutoff:
            raise ValueError("future or unavailable training result")
        if type(r["home_goals"]) is not int or type(r["away_goals"]) is not int:
            raise ValueError("integer scores required")
        if r["home_goals"] < 0 or r["away_goals"] < 0:
            raise ValueError("negative score")
        if not isinstance(r["home_team"], str) or not isinstance(r["away_team"], str):
            raise ValueError("team names required")
    import penaltyblog as pb
    model = pb.models.PoissonGoalsModel(
        [r["home_goals"] for r in rows],
        [r["away_goals"] for r in rows],
        [r["home_team"] for r in rows],
        [r["away_team"] for r in rows],
    )
    model.fit()
    return model


def predict_1x2(model, home_team, away_team):
    """Use upstream prediction result; reject missing or invalid probabilities."""
    from math import isfinite
    result = model.predict(home_team, away_team)
    values = (result.home_win, result.draw, result.away_win)
    if any(type(x) not in (int, float) or not isfinite(x) or x < 0 or x > 1 for x in values):
        raise ValueError("invalid upstream 1X2 probabilities")
    if abs(sum(values) - 1) > 1e-5:
        raise ValueError("upstream probabilities not normalized")
    return {"probs": list(values), "research_only": True, "promotion_eligible": False}
