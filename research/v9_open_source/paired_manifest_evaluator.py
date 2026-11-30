"""Connect structurally validated paired manifests to descriptive offline scoring.

This pipeline deliberately does not authenticate archives or promote research.
"""
from paired_evidence_manifest import validate_paired_evidence
from paired_research_scoring import score_paired_1x2


def evaluate_paired_manifest(records):
    records = list(records)
    manifest = validate_paired_evidence(records)
    scores = score_paired_1x2(records)
    if manifest["fixture_count"] != scores["fixture_count"]:
        raise ValueError("manifest/scoring fixture count mismatch")
    return {
        "fixture_count": manifest["fixture_count"],
        "manifest_sha256": manifest["manifest_sha256"],
        "same_host_fixture_count": manifest["same_host_fixture_count"],
        "all_result_pairs_distinct_hosts": manifest["all_result_pairs_distinct_hosts"],
        "baseline_log_loss": scores["baseline_log_loss"],
        "challenger_log_loss": scores["challenger_log_loss"],
        "baseline_brier": scores["baseline_brier"],
        "challenger_brier": scores["challenger_brier"],
        "delta_log_loss_challenger_minus_baseline":
            scores["delta_log_loss_challenger_minus_baseline"],
        "delta_brier_challenger_minus_baseline":
            scores["delta_brier_challenger_minus_baseline"],
        "independent_sources_authenticated": False,
        "immutable_capture_verified": False,
        "certified_oos_sample_increment": 0,
        "research_only": True,
        "promotion_eligible": False,
        "production_gate": "HOLD/DISABLED",
    }
