"""Research-only adapter to actual penaltyblog model fitting and prediction.

No market odds, no model promotion, and no claims of out-of-sample gains.
Only accepts chronological pre-match training rows supplied by the caller.
"""
from datetime import datetime, timezone
from sys import modules


def _utc(value):
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError("timezone-aware datetime required")
    return value.astimezone(timezone.utc)


def fit_penaltyblog_poisson(training_rows, *, captured_utc):
    """Fit upstream PoissonGoalsModel on strictly earlier final matches.

    training_rows: iterable dicts with kickoff_utc, home_team, away_team,
    home_goals, away_goals, final_available_utc.
    """
    return _fit_penaltyblog(training_rows, captured_utc, "PoissonGoalsModel")


def fit_penaltyblog_bivariate_poisson(training_rows, *, captured_utc):
    """Fit upstream team strengths and a shared scoring rate before the cutoff."""
    return _fit_penaltyblog(training_rows, captured_utc, "BivariatePoissonGoalModel")


def _fit_penaltyblog(training_rows, captured_utc, model_name):
    cutoff = _utc(captured_utc)
    rows = list(training_rows)
    if not rows:
        raise ValueError("empty training set")
    for r in rows:
        if not isinstance(r, dict):
            raise ValueError("invalid training row")
        if not _utc(r["kickoff_utc"]) < _utc(r["final_available_utc"]) < cutoff:
            raise ValueError("future or unavailable training result")
        if type(r["home_goals"]) is not int or type(r["away_goals"]) is not int:
            raise ValueError("integer scores required")
        if r["home_goals"] < 0 or r["away_goals"] < 0:
            raise ValueError("negative score")
        if not isinstance(r["home_team"], str) or not isinstance(r["away_team"], str):
            raise ValueError("team names required")
    import penaltyblog as pb
    model = getattr(pb.models, model_name)(
        [r["home_goals"] for r in rows],
        [r["away_goals"] for r in rows],
        [r["home_team"] for r in rows],
        [r["away_team"] for r in rows],
    )
    model.fit()
    return model


def predict_poisson_1x2(model, home_team, away_team):
    # Actual upstream model instances have already loaded this module. Keep
    # duck-typed callers usable without importing the optional dependency.
    base_class = getattr(modules.get("penaltyblog.models.base_model"), "BaseGoalsModel", ())
    if isinstance(model, base_class):
        from penaltyblog.models import PoissonGoalsModel

        if not isinstance(model, PoissonGoalsModel):
            raise ValueError("fitted Penaltyblog Poisson model required for the Poisson route")
    return predict_1x2(model, home_team, away_team)


def predict_fitted_bivariate_poisson(model, home_team, away_team):
    from penaltyblog.models import BivariatePoissonGoalModel

    if not isinstance(model, BivariatePoissonGoalModel):
        raise ValueError("fitted Penaltyblog bivariate Poisson model required")
    return predict_1x2(model, home_team, away_team)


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
