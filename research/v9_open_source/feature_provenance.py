"""Fail-closed feature provenance gate for offline V9 model evaluations."""
from datetime import datetime, timezone


def _dt(value):
    if not isinstance(value, str):
        raise ValueError("ISO8601 timestamp required")
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("timezone required")
    return dt.astimezone(timezone.utc)


def validate_feature_snapshot(record):
    """Require independently declared availability and extraction times.

    This checks chronology and provenance fields only; it does not verify
    external source truth or guarantee absence of training leakage.
    """
    required = ("fixture_id", "prediction_captured_utc", "features",
                "training_data_cutoff_utc", "model_version")
    if not isinstance(record, dict) or any(k not in record for k in required):
        raise ValueError("missing feature provenance fields")
    captured = _dt(record["prediction_captured_utc"])
    cutoff = _dt(record["training_data_cutoff_utc"])
    if cutoff > captured:
        raise ValueError("training cutoff later than prediction")
    features = record["features"]
    if not isinstance(features, list) or not features:
        raise ValueError("empty feature provenance")
    seen = set()
    for f in features:
        if not isinstance(f, dict) or any(k not in f for k in
            ("name", "source_id", "observed_utc", "available_utc", "extracted_utc")):
            raise ValueError("incomplete feature provenance")
        name = f["name"]
        if not isinstance(name, str) or not name or name in seen:
            raise ValueError("invalid or duplicate feature")
        seen.add(name)
        if not isinstance(f["source_id"], str) or not f["source_id"].strip():
            raise ValueError("missing source ID")
        observed, available, extracted = (_dt(f[k]) for k in
            ("observed_utc", "available_utc", "extracted_utc"))
        if observed > available or available > extracted or extracted > captured:
            raise ValueError("feature was not available before prediction")
    return {"fixture_id": record["fixture_id"], "feature_count": len(features),
            "research_only": True, "promotion_eligible": False}
