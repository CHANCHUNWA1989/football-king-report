"""Research-only readiness checks for genuine historical football replay.

No fixture is counted as a prediction without independently inspectable
pre-kickoff model output and inputs. This module never promotes production.
"""
from datetime import datetime, timezone


def _time(value):
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.astimezone(timezone.utc) if parsed.tzinfo else None
    except (ValueError, OverflowError):
        return None


def audit_replay_readiness(fixtures):
    """Return per-fixture missing evidence, never invented scores or probabilities."""
    results = []
    seen = set()
    seen_match_keys = set()
    for row in fixtures:
        if not isinstance(row, dict):
            raise ValueError("fixture must be a mapping")
        fid = row.get("fixture_id")
        if not isinstance(fid, str) or not fid.strip() or fid in seen:
            raise ValueError("duplicate or missing fixture_id")
        seen.add(fid)
        # A distinct fixture ID must not allow the same real-world match
        # to enter an evaluation twice when canonical match metadata exists.
        match_key = row.get("canonical_match_key")
        if match_key is not None:
            if not isinstance(match_key, str) or not match_key.strip():
                raise ValueError("invalid canonical_match_key")
            normalized_key = match_key.strip().casefold()
            if normalized_key in seen_match_keys:
                raise ValueError("duplicate canonical match")
            seen_match_keys.add(normalized_key)
        missing = []
        kickoff = _time(row.get("kickoff_utc"))
        captured = _time(row.get("prediction_captured_utc"))
        inputs_captured = _time(row.get("inputs_captured_utc"))
        if kickoff is None:
            missing.append("valid_kickoff_utc")
        if match_key is None:
            missing.append("canonical_match_key")
        if captured is None or kickoff is None or captured >= kickoff:
            missing.append("verified_pre_kickoff_prediction_timestamp")
        if inputs_captured is None or kickoff is None or inputs_captured >= kickoff:
            missing.append("verified_pre_kickoff_inputs_timestamp")
        if not isinstance(row.get("model_version"), str) or not row["model_version"].strip():
            missing.append("model_version")
        if not isinstance(row.get("input_archive_sha256"), str) or len(row["input_archive_sha256"]) != 64 or any(c not in "0123456789abcdef" for c in row["input_archive_sha256"]):
            missing.append("input_archive_sha256")
        if not isinstance(row.get("prediction_archive_sha256"), str) or len(row["prediction_archive_sha256"]) != 64 or any(c not in "0123456789abcdef" for c in row["prediction_archive_sha256"]):
            missing.append("prediction_archive_sha256")
        probs = row.get("probs_1x2")
        from math import isfinite
        if not isinstance(probs, (list, tuple)) or len(probs) != 3 or any(type(x) not in (int, float) or not isfinite(x) or x < 0 or x > 1 for x in probs) or abs(sum(probs) - 1) > 1e-8:
            missing.append("valid_pre_kickoff_probs_1x2")
        # User-provided timestamps and hashes alone are NOT proof of independent capture.
        # Caller-controlled flags are not independent verification evidence.
        # Until an external verifier is integrated, fail closed unconditionally.
        missing.append("independently_verified_pre_kickoff_archive")
        results.append({"fixture_id": fid, "structurally_ready": not missing,
                        "missing": missing, "research_only": True,
                        "certified_oos_sample_increment": 0,
                        "production_gate": "HOLD/DISABLED"})
    return {"fixture_count": len(results), "structurally_ready_count": sum(x["structurally_ready"] for x in results),
            "fixtures": results, "research_only": True, "production_gate": "HOLD/DISABLED"}
