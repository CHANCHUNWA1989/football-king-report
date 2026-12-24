"""Leakage-resistant chronological folds requiring result availability timestamps.

Research-only: no external provenance authentication or production promotion.
"""
from datetime import datetime, timedelta, timezone
from paired_evaluation import validate


def _utc(value):
    if not isinstance(value, datetime) or value.tzinfo is None:
        raise ValueError("aware timestamp required")
    return value.astimezone(timezone.utc)


def available_result_folds(predictions, result_available_utc, *,
                           min_train=30, test_size=10, embargo_hours=24):
    if type(min_train) is not int or type(test_size) is not int or type(embargo_hours) not in (int, float):
        raise ValueError("invalid fold parameters")
    if min_train < 1 or test_size < 1 or embargo_hours < 0:
        raise ValueError("invalid fold parameters")
    rows = list(predictions)
    ids = [p.fixture_id for p in rows]
    if len(ids) != len(set(ids)) or not rows:
        raise ValueError("empty or duplicate fixtures")
    if set(ids) != set(result_available_utc):
        raise ValueError("missing or extra result availability")
    for p in rows:
        validate(p)
        if _utc(result_available_utc[p.fixture_id]) <= _utc(p.kickoff_utc):
            raise ValueError("result availability must follow kickoff")
    ordered = sorted(rows, key=lambda p: (_utc(p.kickoff_utc), p.fixture_id))
    folds = []
    for start in range(min_train, len(ordered), test_size):
        test = ordered[start:start + test_size]
        if len(test) != test_size:
            break
        cutoff = min(_utc(p.captured_utc) for p in test) - timedelta(hours=embargo_hours)
        train = [p for p in ordered[:start]
                 if _utc(result_available_utc[p.fixture_id]) < cutoff]
        if len(train) < min_train:
            continue
        folds.append({"train_ids": [p.fixture_id for p in train],
                      "test_ids": [p.fixture_id for p in test],
                      "train_count": len(train), "test_count": len(test),
                      "train_result_cutoff_utc": cutoff.isoformat(),
                      "research_only": True, "promotion_eligible": False})
    if not folds:
        raise ValueError("insufficient availability-safe folds")
    return folds
