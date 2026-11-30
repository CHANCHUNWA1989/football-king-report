"""Fail-closed external evidence eligibility gate for V9 research reports.

Metadata-only checks NEVER authenticate remote content. External verification
must be supplied as separately archived attestations by a trusted verifier.
No user-supplied flag can enable production promotion here.
"""
from datetime import datetime, timezone
from paired_evidence_manifest import validate_paired_evidence


def classify_evidence(records, *, verifier_attestations=None):
    records = list(records)
    structural = validate_paired_evidence(records)
    attestations = list(verifier_attestations or [])
    ids = {r["fixture_id"] for r in records}
    result_available_by_id = {
        r["fixture_id"]: datetime.fromisoformat(r["result_available_utc"].replace("Z", "+00:00")).astimezone(timezone.utc)
        for r in records
    }
    attested = set()
    for att in attestations:
        if not isinstance(att, dict) or any(k not in att for k in
                ("fixture_id", "archive_sha256", "verifier_id", "verified_utc")):
            raise ValueError("incomplete verifier attestation")
        fid = att["fixture_id"]
        if fid not in ids or fid in attested:
            raise ValueError("unknown or duplicate attestation")
        if not isinstance(att["archive_sha256"], str) or len(att["archive_sha256"]) != 64 or any(
                c not in "0123456789abcdef" for c in att["archive_sha256"]):
            raise ValueError("invalid archive digest")
        if not isinstance(att["verifier_id"], str) or not att["verifier_id"].strip():
            raise ValueError("missing verifier")
        ts = datetime.fromisoformat(att["verified_utc"].replace("Z", "+00:00"))
        if ts.tzinfo is None:
            raise ValueError("unaware verification timestamp")
        if ts.astimezone(timezone.utc) > datetime.now(timezone.utc):
            raise ValueError("verification timestamp is in the future")
        if ts.astimezone(timezone.utc) < result_available_by_id[fid]:
            raise ValueError("verification timestamp predates result availability")
        attested.add(fid)
    return {"fixture_count": len(ids), "manifest_sha256": structural["manifest_sha256"],
            "attestation_metadata_count": len(attested),
            "attestation_metadata_complete": attested == ids,
            "independent_external_verification_performed": False,
            "trusted_signature_verified": False,
            "immutable_archive_verified": False,
            "production_gate": "HOLD/DISABLED",
            "promotion_eligible": False, "research_only": True}
