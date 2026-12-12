"""Strict evidence-gated paired walk-forward evaluation for research only.

The manifest is metadata supplied by the caller. Passing it does not
authenticate external sources, prove immutability, or authorize production.
"""
from datetime import datetime, timezone
from paired_evidence_manifest import validate_paired_evidence
from paired_evaluation import Prediction
from paired_walk_forward import evaluate_walk_forward_pair


def _parse(s):
    d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    if d.tzinfo is None:
        raise ValueError("aware ISO timestamp required")
    return d.astimezone(timezone.utc)


def evaluate_manifest_walk_forward(records, *, min_train=30,
                                   test_size=10, embargo_hours=24):
    records = list(records)
    manifest = validate_paired_evidence(records)
    baseline, challenger, availability = [], [], {}
    for r in records:
        kickoff, captured = _parse(r["kickoff_utc"]), _parse(r["captured_utc"])
        outcome = 0 if r["home_goals"] > r["away_goals"] else (
            1 if r["home_goals"] == r["away_goals"] else 2)
        common = (r["fixture_id"], kickoff, captured)
        baseline.append(Prediction(*common, tuple(r["baseline_probs"]), outcome))
        challenger.append(Prediction(*common, tuple(r["challenger_probs"]), outcome))
        availability[r["fixture_id"]] = _parse(r["result_available_utc"])
    report = evaluate_walk_forward_pair(
        baseline, challenger, availability, min_train=min_train,
        test_size=test_size, embargo_hours=embargo_hours)
    return {"manifest_sha256": manifest["manifest_sha256"],
            "manifest_fixture_count": manifest["fixture_count"],
            "walk_forward": report, "external_evidence_verified": False,
            "immutable_capture_verified": False, "research_only": True,
            "promotion_eligible": False}
