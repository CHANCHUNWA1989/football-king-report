"""Fail-closed chronological walk-forward split for offline V9 research."""
from datetime import timezone
from paired_evaluation import Prediction, validate


def walk_forward_folds(predictions: list[Prediction], *, min_train=30, test_size=10, embargo_hours=24):
    if min_train < 1 or test_size < 1 or embargo_hours < 0:
        raise ValueError("invalid fold configuration")
    ids = [p.fixture_id for p in predictions]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate fixture IDs")
    for p in predictions:
        validate(p)
    ordered = sorted(predictions, key=lambda p: (p.kickoff_utc, p.fixture_id))
    folds = []
    for start in range(min_train, len(ordered), test_size):
        test = ordered[start:start + test_size]
        if len(test) != test_size:
            break
        first_test = test[0].kickoff_utc.astimezone(timezone.utc)
        from datetime import timedelta
        cutoff = first_test - timedelta(hours=embargo_hours)
        train = [p for p in ordered[:start] if p.kickoff_utc.astimezone(timezone.utc) < cutoff]
        if len(train) < min_train:
            continue
        if set(p.fixture_id for p in train) & set(p.fixture_id for p in test):
            raise ValueError("train/test fixture overlap")
        folds.append({"train_ids": [p.fixture_id for p in train],
                      "test_ids": [p.fixture_id for p in test],
                      "train_count": len(train), "test_count": len(test),
                      "research_only": True, "promotion_eligible": False})
    if not folds:
        raise ValueError("insufficient chronological embargo-separated folds")
    return folds
