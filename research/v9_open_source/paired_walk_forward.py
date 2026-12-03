"""Research-only paired 1X2 scores on availability-safe walk-forward test folds.

Consumes frozen predictions and independently reconciled outcomes provided by caller.
Does not fetch, authenticate, or certify real evidence.
"""
from datetime import timezone

from availability_walk_forward import available_result_folds
from paired_evaluation import compare_paired, scores, validate


def evaluate_walk_forward_pair(baseline, challenger, result_available_utc, *,
                               min_train=30, test_size=10, embargo_hours=24):
    baseline, challenger = list(baseline), list(challenger)
    b = {p.fixture_id: p for p in baseline}
    c = {p.fixture_id: p for p in challenger}
    if len(b) != len(baseline) or len(c) != len(challenger) or not b or b.keys() != c.keys():
        raise ValueError("duplicate or mismatched fixture sets")
    for fixture_id in b:
        old, new = b[fixture_id], c[fixture_id]
        validate(old)
        validate(new)
        if (old.kickoff_utc.astimezone(timezone.utc) != new.kickoff_utc.astimezone(timezone.utc)
                or old.outcome != new.outcome):
            raise ValueError("fixture outcome or kickoff mismatch")
        if old.captured_utc.astimezone(timezone.utc) != new.captured_utc.astimezone(timezone.utc):
            raise ValueError("paired prediction timestamps or outcomes mismatch")
    folds = available_result_folds(
        baseline, result_available_utc, min_train=min_train,
        test_size=test_size, embargo_hours=embargo_hours)
    test_ids = [fixture_id for fold in folds for fixture_id in fold["test_ids"]]
    if len(test_ids) != len(set(test_ids)):
        raise ValueError("reused test fixture")
    paired = compare_paired([b[x] for x in test_ids], [c[x] for x in test_ids])
    return {"fold_count": len(folds), "test_fixture_count": len(test_ids),
            "train_result_cutoffs_utc": [f["train_result_cutoff_utc"] for f in folds],
            "paired": paired, "external_evidence_verified": False,
            "research_only": True, "promotion_eligible": False}
