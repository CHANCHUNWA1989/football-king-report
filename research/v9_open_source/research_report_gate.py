"""Single fail-closed research report entry point for paired JSONL evaluation.

Never interprets self-declared external URLs or attestations as verified.
"""
from evidence_eligibility_gate import classify_evidence
from manifest_jsonl_intake import load_manifest_jsonl
from manifest_walk_forward import evaluate_manifest_walk_forward


def build_research_report(path, *, verifier_attestations=None,
                          min_train=30, test_size=10, embargo_hours=24):
    rows = load_manifest_jsonl(path)
    evidence = classify_evidence(rows, verifier_attestations=verifier_attestations)
    evaluation = evaluate_manifest_walk_forward(
        rows, min_train=min_train, test_size=test_size,
        embargo_hours=embargo_hours)
    return {
        "manifest_sha256": evidence["manifest_sha256"],
        "fixture_count": evidence["fixture_count"],
        "attestation_metadata_count": evidence["attestation_metadata_count"],
        "walk_forward": evaluation["walk_forward"],
        "evidence_gaps": [
            "External prediction capture not independently authenticated",
            "Result source independence not externally verified",
            "Archive immutability and verifier signature not validated",
            "Model parameter training provenance not verified",
        ],
        "verified_real_fixture_count": 0,
        "certified_accuracy": None,
        "certified_ev": None,
        "production_gate": "HOLD/DISABLED",
        "research_only": True,
        "promotion_eligible": False,
    }
