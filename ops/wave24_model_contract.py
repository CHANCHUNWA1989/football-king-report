"""Offline research contract; metadata is not authenticated evidence."""
from dataclasses import dataclass
from datetime import datetime, timezone
import math

MODELS = frozenset(("poisson", "dixon_coles", "elo", "penaltyblog_bivariate"))


def utc(value):
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError("timezone-aware datetime required")
    return value.astimezone(timezone.utc)


@dataclass(frozen=True)
class Forecast:
    fixture_id: str
    model: str
    kickoff: datetime
    cutoff: datetime
    captured: datetime
    training_available_until: datetime
    probabilities: tuple[float, float, float]


def validate(forecast):
    if not isinstance(forecast, Forecast):
        raise ValueError("invalid forecast")
    if not isinstance(forecast.fixture_id, str) or not forecast.fixture_id.strip():
        raise ValueError("missing fixture identity")
    if forecast.model not in MODELS:
        raise ValueError("unknown model")
    kickoff, cutoff, captured, training = map(utc, (
        forecast.kickoff, forecast.cutoff, forecast.captured,
        forecast.training_available_until))
    if not training <= cutoff <= captured < kickoff:
        raise ValueError("invalid information chronology")
    p = forecast.probabilities
    if not isinstance(p, tuple) or len(p) != 3:
        raise ValueError("expected immutable home/draw/away vector")
    if any(type(x) not in (int, float) or not 0 <= x <= 1 or
           not math.isfinite(x) for x in p):
        raise ValueError("invalid probability")
    if abs(math.fsum(p) - 1) > 1e-8:
        raise ValueError("probabilities not normalized")


def compare_contract(forecasts):
    rows = tuple(forecasts)
    for row in rows:
        validate(row)
    if len(rows) != len(MODELS) or {r.model for r in rows} != MODELS:
        raise ValueError("exactly one forecast per model required")
    if len({(r.fixture_id, utc(r.kickoff), utc(r.cutoff)) for r in rows}) != 1:
        raise ValueError("fixture or information cutoff mismatch")
    return {"fixture_id": rows[0].fixture_id,
            "probabilities": {r.model: r.probabilities for r in rows},
            "status": "HOLD", "production_recommendations": "DISABLED",
            "research_only": True, "promotion_eligible": False,
            "source_authenticated": False}
