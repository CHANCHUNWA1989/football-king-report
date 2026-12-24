"""Offline-only admission controller; never invokes external tools."""
from evidence_verifier import verify_evidence
from skill_router import select_skill

def admit(role, health, signed_proofs, key, quota, request_id, registry=None, now=None):
    if not isinstance(health, dict) or not isinstance(signed_proofs, dict):
        return None
    if not isinstance(request_id, str) or not request_id:
        return None
    eligible = {}
    for provider, state in health.items():
        envelope = signed_proofs.get(provider)
        if not isinstance(envelope, dict):
            continue
        proof = envelope.get("proof")
        if not isinstance(proof, dict) or proof.get("provider") != provider or proof.get("request_id") != request_id:
            continue
        if type(proof.get("units")) is not int or proof["units"] <= 0:
            continue
        if verify_evidence(proof, envelope.get("signature"), key, now):
            eligible[provider] = state
    selected = select_skill(role, eligible, registry)
    if selected is None:
        return None
    if not quota.reserve(request_id, signed_proofs[selected]["proof"]["units"]):
        return None
    return selected
