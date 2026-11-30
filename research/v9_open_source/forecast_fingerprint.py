"""Deterministic research forecast fingerprints; hashes do not prove capture time."""
from datetime import datetime, timezone
from hashlib import sha256
from math import isfinite
import json


def fingerprint_forecast(record):
    if not isinstance(record, dict):
        raise ValueError("forecast record must be an object")
    required = ("fixture_id", "kickoff_utc", "captured_utc", "model_version",
                "home_win", "draw", "away_win")
    if any(k not in record for k in required):
        raise ValueError("incomplete forecast record")
    for key in ("fixture_id", "model_version"):
        if not isinstance(record[key], str) or not record[key].strip():
            raise ValueError("invalid forecast identifier")
    times = []
    for key in ("captured_utc", "kickoff_utc"):
        if not isinstance(record[key], str):
            raise ValueError("invalid timestamp")
        try:
            dt = datetime.fromisoformat(record[key].replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("invalid timestamp") from exc
        if dt.tzinfo is None:
            raise ValueError("timezone-aware timestamp required")
        times.append(dt.astimezone(timezone.utc))
    if not times[0] < times[1]:
        raise ValueError("forecast must precede kickoff")
    if times[0] > datetime.now(timezone.utc):
        raise ValueError("future capture timestamp")
    probs = [record[k] for k in ("home_win", "draw", "away_win")]
    if any(type(v) not in (float, int) or not isfinite(v) or v < 0 or v > 1 for v in probs):
        raise ValueError("invalid probabilities")
    if abs(sum(probs) - 1.0) > 1e-8:
        raise ValueError("probabilities must sum to one")
    # Any declared model inputs must be fingerprinted too; otherwise two forecasts\n    # with different underlying rates can share a digest when probabilities match.\n    model_inputs = record.get("model_inputs")\n    if model_inputs is not None:\n        if not isinstance(model_inputs, dict) or not model_inputs:\n            raise ValueError("model_inputs must be a nonempty object")\n        for key, value in model_inputs.items():\n            if not isinstance(key, str) or not key.strip():\n                raise ValueError("invalid model input key")\n            if type(value) not in (int, float, str) or (\n                    type(value) in (int, float) and not isfinite(value)):\n                raise ValueError("invalid model input value")\n    canonical = {"fixture_id": record["fixture_id"], "model_version": record["model_version"],
                 "captured_utc": times[0].isoformat(), "kickoff_utc": times[1].isoformat(),
                 "probs": probs, "model_inputs": model_inputs}
    digest = sha256(json.dumps(canonical, sort_keys=True, separators=(",", ":"),
                               allow_nan=False).encode("utf-8")).hexdigest()
    return {"forecast_sha256": digest, "canonical_forecast": canonical,
            "hash_integrity_only": True, "trusted_capture_time_verified": False,
            "immutable_external_archive_verified": False,
            "certified_oos_sample_increment": 0, "research_only": True,
            "promotion_eligible": False, "production_gate": "HOLD/DISABLED"}
