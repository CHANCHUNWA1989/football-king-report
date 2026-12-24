"""Research selection with cost evidence; does not execute tools."""
from cost_gate import allow_request
from skill_router import select_skill

def select_zero_cost_skill(role, health, evidence, registry=None, now=None):
    if not isinstance(health, dict) or not isinstance(evidence, dict):
        return None
    eligible = {}
    for skill_id, state in health.items():
        proof = evidence.get(skill_id)
        if isinstance(proof, dict) and proof.get("provider") == skill_id and allow_request(proof, now):
            eligible[skill_id] = state
    return select_skill(role, eligible, registry)
