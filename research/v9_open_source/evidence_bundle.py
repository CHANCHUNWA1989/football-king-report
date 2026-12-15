"""Research-only evidence bundle join, rejecting mismatched fixture/model metadata."""
from paired_evaluation import validate
from feature_provenance import validate_feature_snapshot


def validate_join(prediction, feature_record, *, expected_model):
    validate(prediction)
    if not isinstance(feature_record, dict):
        raise ValueError("feature record required")
    if feature_record.get("fixture_id") != prediction.fixture_id:
        raise ValueError("fixture ID mismatch")
    if feature_record.get("model_version") != expected_model:
        raise ValueError("model version mismatch")
    from datetime import datetime, timezone
    captured = datetime.fromisoformat(feature_record["prediction_captured_utc"].replace("Z", "+00:00"))
    if captured.tzinfo is None or captured.astimezone(timezone.utc) != prediction.captured_utc.astimezone(timezone.utc):
        raise ValueError("prediction timestamp mismatch")
    feature_result = validate_feature_snapshot(feature_record)
    return {"fixture_id": prediction.fixture_id, "feature_count": feature_result["feature_count"],
            "research_only": True, "promotion_eligible": False}
