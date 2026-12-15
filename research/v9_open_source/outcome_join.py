"""Join frozen predictions with reconciled results, fail closed on mismatches.

A valid join is research-only; source authentication and out-of-sample
performance are separate, mandatory verification steps.
"""
from paired_evaluation import Prediction, validate
from result_reconciliation import reconcile_results


def attach_verified_outcome(prediction: Prediction, first_result, second_result):
    validate(prediction)
    result = reconcile_results(first_result, second_result)
    if result["fixture_id"] != prediction.fixture_id:
        raise ValueError("prediction/result fixture mismatch")
    if result["outcome"] != prediction.outcome:
        raise ValueError("prediction/result outcome mismatch")
    return {"fixture_id": prediction.fixture_id, "outcome": result["outcome"],
            "two_source_consistent": True,
            "external_source_authenticated": False,
            "research_only": True, "promotion_eligible": False}
